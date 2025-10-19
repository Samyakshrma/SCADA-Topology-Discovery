import uvicorn
from fastapi import FastAPI
from psycopg2.extras import RealDictCursor
from redis.cluster import get_connection
from typing_extensions import List
from fastapi import FastAPI, HTTPException
from utils.db.main import Database

from schemas import VersionData, VersionDataCreate
from psycopg2 import sql
from routers.network import fetch_network_data , fetch_all_versions_data,fetch_network_data_by_id
from routers.netflow import fetch_netflow_data
from routers.syslog import fetch_syslog_data
from routers.ssh import executeCommand
import sys
from schemas import EventData, SysLogData
import socketio
import asyncio

from syslog_prediction import SyslogMessage, predict
from services.cron_manager import start_crons
from services.metrics import (instrumentator, routers_metric, interfaces_metric, connection_metric, in_packet_error_metric, in_packet_metric, out_packet_error_metric, out_packet_metric)
from services.discover_network import discover_network
from snmp_prediction import PredictionRequest, predict_failure

sio = socketio.AsyncServer(async_mode='asgi')
app = FastAPI()

app_sio = socketio.ASGIApp(sio, app)


router_metric_dict = {}

instrumentator.instrument(app)
instrumentator.expose(app)

connection_metric.set(0)
routers_metric.set(0)
interfaces_metric.set(0)
in_packet_metric.set(0)
out_packet_metric.set(0)
in_packet_error_metric.set(0)
out_packet_error_metric.set(0)


@app.get("/metrics")
async def metrics():
    return{} 

@app.get("/")
def read_root():
    return {
        "status": "OK"
    }

@app.get("/network/discovery")
def discover_gns_network():
    discover_network()

@app.get("/network")
def get_network():
    return fetch_network_data()

@app.get("/network-history")
def get_network():
    return fetch_all_versions_data()

@app.get("/network/{Id}")
def get_network(Id: float):
    return fetch_network_data_by_id(Id)

@app.post("/ssh")
def run_command(ip:str ,command: str):
    response = executeCommand(ip,command)
    return response

@app.get("/syslog", response_model=List[SysLogData])
def get_syslog():
    events = fetch_syslog_data()
    return [SysLogData(
        id=row[0],
        timestamp1=row[1],
        timestamp2=row[2],
        ip_address=row[3],
        # system=row[4],
        severity=row[5],
        # config_type=row[6],
        # description=row[7],
        message=f'{row[4]}-{row[6]}:{row[7]}'
    ) for row in events]


@app.get("/netflow", response_model=List[EventData])
def get_netflow():
    events = fetch_netflow_data()  # Assuming this function fetches data from a database
    return [EventData(
        id=row[0],
        timestamp=row[1],
        event_type=row[2],
        action=row[3],
        protocol=row[4],
        src_ip=row[5],
        src_port=row[6],
        dst_ip=row[7],
        dst_port=row[8],
        x_src_ip=row[9],
        x_src_port=row[10],
        x_dst_ip=row[11],
        x_dst_port=row[12],
        in_bytes=row[13],
        out_bytes=row[14]

    ) for row in events]


@app.get("/netflow/{Ip}", response_model=List[EventData])
def get_netflow(Ip: str):
    events = fetch_netflow_data()  # Assuming this function fetches data from a database
    matching_events = []  # List to collect all matching rows

    for row in events:
        if row[5] == Ip or row[7] == Ip:
            matching_events.append(EventData(
                id=row[0],
                timestamp=row[1],
                event_type=row[2],
                action=row[3],
                protocol=row[4],
                src_ip=row[5],
                src_port=row[6],
                dst_ip=row[7],
                dst_port=row[8],
                x_src_ip=row[9],
                x_src_port=row[10],
                x_dst_ip=row[11],
                x_dst_port=row[12],
                in_bytes=row[13],
                out_bytes=row[14]
            ))

    # Return all matching events after the loop
    return matching_events


@app.post("/versions/",)
def create_version_data(data: VersionDataCreate):
    db = Database()
    conn = db.get_connection()

    # Use RealDictCursor to get dictionary-like rows
    cur = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # Insert into version_data with auto-incrementing version
        query = sql.SQL("""
            INSERT INTO version_data (nodes, interfaces, connections)
            VALUES (%s, %s, %s)
            RETURNING version, nodes, interfaces, connections;
        """)
        cur.execute(query, (data.nodes, data.interfaces, data.connections))

        # Fetch result as a dictionary
        result = cur.fetchone()
        conn.commit()

        return {
            "version": result["version"],
            "nodes": result["nodes"],
            "interfaces": result["interfaces"],
            "connections": result["connections"]
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()
        

@app.get("/versions/{version}",)
def get_version(version: float):

    try:
        db = Database()
        conn = db.get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        # Retrieve data for a specific version
        query = """
            SELECT version, nodes, interfaces, connections 
            FROM version_data
            WHERE version = %s;
        """
        cur.execute(query, (version,))
        version_row = cur.fetchone()

        if not version_row:
            raise HTTPException(status_code=404, detail="Version not found")

        nodes_ids = version_row["nodes"]
        interfaces_ids = version_row["interfaces"]
        connections_ids = version_row["connections"]

        # Fetch related data
        cur.execute("SELECT * FROM nodes WHERE id = ANY(%s);", (nodes_ids,))
        nodes_data = [dict(row) for row in cur.fetchall()]

        cur.execute("SELECT * FROM interfaces WHERE id = ANY(%s);", (interfaces_ids,))
        interfaces_data = [dict(row) for row in cur.fetchall()]

        cur.execute("SELECT * FROM connections WHERE id = ANY(%s);", (connections_ids,))
        connections_data = [dict(row) for row in cur.fetchall()]
        cur.close()
        conn.close()

        # Return the detailed version data
        return {
            "version": version_row["version"],
            "nodes": nodes_data,
            "interfaces": interfaces_data,
            "connections": connections_data
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


from psycopg2.extras import RealDictCursor
from fastapi import HTTPException

@app.get("/versions/", )  #response_model=list[VersionData]
def list_versions():
    db = Database()
    conn = db.get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # Retrieve all version data
        query = """
            SELECT version, nodes, interfaces, connections 
            FROM version_data;
        """
        cur.execute(query)
        results = cur.fetchall()

        all_versions = []
        for version_row in results:
            nodes_ids = version_row["nodes"]
            interfaces_ids = version_row["interfaces"]
            connections_ids = version_row["connections"]

            # Fetch related data
            cur.execute("SELECT * FROM nodes WHERE id = ANY(%s);", (nodes_ids,))
            nodes_data = [dict(row) for row in cur.fetchall()]

            cur.execute("SELECT * FROM interfaces WHERE id = ANY(%s);", (interfaces_ids,))
            interfaces_data = [dict(row) for row in cur.fetchall()]

            cur.execute("SELECT * FROM connections WHERE id = ANY(%s);", (connections_ids,))
            connections_data = [dict(row) for row in cur.fetchall()]

            # Append the detailed version data
            all_versions.append({
                "version": version_row["version"],
                "nodes": nodes_data,
                "interfaces": interfaces_data,
                "connections": connections_data
            })

        return all_versions

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        cur.close()
        conn.close()

@app.get("/mock-publish")
def mock_publish():
    routers_metric.inc(5)
    connection_metric.inc(12)
    interfaces_metric.inc(10)
    in_packet_metric.inc(40)
    out_packet_metric.inc(65)
    in_packet_error_metric.inc(2)
    out_packet_error_metric.inc(1)


@app.post("/syslog/prediction/")
async def predict_result(syslog_message: SyslogMessage):
    return predict(syslog_message=[{
        "event": syslog_message.event,
        "recv_date": syslog_message.recv_date,
        "ip":syslog_message.ip,
        "severity": syslog_message.severity,
        "message": syslog_message.message
    }])
    
@app.post("/snmp/prediction")
async def predict_snmp_result(request: PredictionRequest):
    return predict_failure(
        {
            "inbound_octets": request.inbound_octets,
            "outbound_octets": request.outbound_octets,
            "inbound_errors": request.inbound_errors,
            "outbound_errors": request.outbound_errors,
            "admin_status": request.admin_status,
            "oper_status": request.oper_status
        }
    )

@sio.event
async def connect(sid, environ):
    print("New-Connection ", sid)
    await sio.emit("status", {"data": "Connected"})

@sio.event
async def disconnect(sid):
    print("Disconnected ", sid)

if __name__ == "__main__":
    uvicorn.run(app_sio, host="0.0.0.0", port=8000)