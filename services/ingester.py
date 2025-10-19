from utils.db.main import Database
import traceback
from services.metrics import (routers_metric, connection_metric, interfaces_metric, in_packet_metric, out_packet_metric)
class Ingester:
    def __init__(self):
        self.db = Database()

    def ingest_syslog(self, data):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO syslog (recv_date, occur_date, ip, system, severity, event, message)
                VALUES (%(recv_date)s, %(occur_date)s, %(ip)s, %(system)s, %(severity)s, %(event)s, %(message)s)
                """,
                data
            )
            conn.commit()  # Commit the transaction
            print("Syslog entry inserted successfully.")
        except Exception as e:
            print(f"Error inserting syslog entry: {e}")
            conn.rollback()  # Rollback in case of error
        finally:
            cursor.close()  # Always close the cursor

    def ingest_netflow(self, data):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO netflow (date_first_seen, event, xevent, proto, src_ip, src_port, dst_ip, dst_port,
                    x_src_ip, x_src_port, x_dst_ip, x_dst_port, in_bytes, out_bytes)
                VALUES (%(date_first_seen)s, %(event)s, %(xevent)s, %(proto)s, %(src_ip)s, %(src_port)s, %(dst_ip)s, %(dst_port)s,
                        %(x_src_ip)s, %(x_src_port)s, %(x_dst_ip)s, %(x_dst_port)s, %(in_bytes)s, %(out_bytes)s)
                """,
                data
            )
            conn.commit()  # Commit the transaction
            print("NetFlow log inserted successfully.")
        except Exception as e:
            print(f"Error inserting netflow log: {e}")
            conn.rollback()  # Rollback in case of error
        finally:
            cursor.close()  # Always close the cursor

    def ingest_network(self, nodes, connections):
        conn = self.db.get_connection()
        snapshot = {
            'nodes': [],
            'interfaces': [],
            'connections': []
        }
        cursor = conn.cursor()
        try:
            for node in nodes:
                if not node.get('host_name') or not node.get('systemDescription'):
                    print(f"Skipping node due to missing required fields: {node}")
                    continue
                try:
                    cursor.execute(
                        """
                        INSERT INTO nodes (host, systemdescription)
                        VALUES (%s, %s)
                        RETURNING id
                        """,
                        (node['host_name'], node["systemDescription"])
                    )
                    node_id = cursor.fetchone()[0]
                    snapshot["nodes"].append(node_id)

                    interface_indices = node['interfaces'].keys()
                    for int_index in interface_indices:
                        params = (
                            int_index,
                            node['interfaces'][int_index].get('mac'),
                            True if node['interfaces'][int_index].get('adminStatus')=='UP' else False,
                            True if node['interfaces'][int_index].get('operationalStatus') == 'UP' else False,
                            node['interfaces'][int_index].get('name'),
                            node['interfaces'][int_index].get('ip'),
                            node['host_name']
                        )
                        # print(params)
                        cursor.execute(
                            """
                            INSERT INTO interfaces (interface_index, mac_address, adminstatus, operationalstatus, interface, ip, node_id)
                            VALUES (%s, %s, %s, %s, %s, %s, (SELECT id FROM nodes WHERE host = %s ORDER BY id DESC LIMIT 1))
                            RETURNING id
                            """, params                        
                        )
                        interface_id = cursor.fetchone()[0]
                        snapshot["interfaces"].append(interface_id)
                        
                        # increment interface count
                        interfaces_metric.inc()
                        print('increasing interface metric')
                    
                    # increment router count
                    routers_metric.inc()
                    print('increasing router metric')

                    in_packet_count = 0
                    out_packet_count = 0
                    metrics = node.get('metrics')
                    if metrics and metrics.get('ifInUcastPkts'):
                        in_packet_count += metrics['ifInUcastPkts']
                    if metrics and metrics.get('ifInNUcastPkts'):
                        in_packet_count += metrics['ifInNUcastPkts']
                    if metrics and metrics.get('ifOutUcastPkts'):
                        out_packet_count += metrics['ifOutUcastPkts']
                    if metrics and metrics.get('ifOutNUcastPkts'):
                        out_packet_count += metrics['ifOutNUcastPkts']

                    print('increasing packet metrics')
                    in_packet_metric.inc(in_packet_count)
                    out_packet_metric.inc(out_packet_count)
                    

                except Exception as e:
                    print("error trying to write nodes and interfaces",e)
                
                    
            for connection in connections:
                try:
                    cursor.execute(
                        """
                        INSERT INTO connections (ip1, ip2)
                        VALUES (%s, %s)
                        RETURNING id
                        """,
                        connection
                    )
                    connection_id = cursor.fetchone()[0]
                    
                    snapshot["connections"].append(connection_id)

                    # increment connection count
                    connection_metric.inc
                
                except Exception as e:
                    print('connection_write', e)
            
            try:
                import json
                print(json.dumps(snapshot, indent=4))
                cursor.execute(
                    """
                    insert into version_data (nodes, interfaces, connections)
                    values (%s, %s, %s)
                    """,(snapshot["nodes"], snapshot["interfaces"], snapshot["connections"])
                )
            except Exception as e:
                print(f"Error inserting version data: {e}\n")

            conn.commit()  # Commit the transaction
            print("Network data inserted successfully.")
        except Exception as e:
            print(f"Error inserting network data: {e}\n")
            conn.rollback()
            traceback.print_exc()