from utils.db.main import Database

database = Database()

def fetch_network_data():
    db = database.get_connection()
    cursor = db.cursor()
    try:
        # Fetching the latest version row
        get_latest_version_query = """
            SELECT * 
            FROM version_data
            ORDER BY version DESC
            LIMIT 1;
        """
        cursor.execute(get_latest_version_query)
        latest_version_row = cursor.fetchone()

        if not latest_version_row:
            raise ValueError("No version data found in the table!")

        latest_version_id = latest_version_row[0]

        # Fetching node IDs, connection IDs, and interface IDs from the latest version
        get_version_data_query = f"""
            SELECT nodes, connections, interfaces
            FROM version_data
            WHERE version = {latest_version_id};
        """
        cursor.execute(get_version_data_query)
        version_data = cursor.fetchone()

        if not version_data:
            raise ValueError(f"No data found for version id: {latest_version_id}")

        # Assuming version_data contains 'nodes', 'connections', and 'interfaces' as arrays of IDs
        node_ids = tuple(version_data[0]) if version_data[0] else ()
        connection_ids = tuple(version_data[1]) if version_data[1] else ()
        interface_ids = tuple(version_data[2]) if version_data[2] else ()

        # Fetching nodes and interfaces data
        get_nodes_query = f"""
            SELECT n.id , n.host, i.interface, i.ip
            FROM nodes n
            JOIN interfaces i ON n.id = i.node_id
            WHERE n.id IN {node_ids} AND i.id IN {interface_ids}
            ORDER BY n.id;
        """
        cursor.execute(get_nodes_query)
        nodes_pre = cursor.fetchall()

        # Fetching connections data
        get_connections_query = f"""
            SELECT id, ip1, ip2
            FROM connections
            WHERE id IN {connection_ids};
        """
        cursor.execute(get_connections_query)
        connections_pre = cursor.fetchall()

        print("Fetched network data successfully.")

        # Dictionary to group interfaces by node
        nodes_dict = {}

        # Process node/interface data
        for row in nodes_pre:
            node_id, host, interface, ip = row
            if node_id not in nodes_dict:
                nodes_dict[node_id] = {
                    "id": node_id,
                    "type": "pc",  # Assuming type is "pc" for all, adjust if necessary
                    "name": host,  # Host as the name of the node
                    "interfaces": []
                }

            # Append each interface to the corresponding node
            nodes_dict[node_id]["interfaces"].append({
                "ip": ip,
                "name": interface
            })

        # Convert dictionary to list of nodes
        nodes = list(nodes_dict.values())

        # Process connections data and format into JSON
        connections = []
        for conn in connections_pre:
            conn_id, ip1, ip2 = conn
            connections.append({
                "id": conn_id,
                "source": ip1,
                "target": ip2
            })

        # For debugging purposes
        print(f'Nodes: {nodes}')
        print(f'Connections: {connections}')

        # Return the structured data
        return {
            "nodes": nodes,
            "connections": connections
        }
    finally:
        cursor.close()



def fetch_all_versions_data():
    db = database.get_connection()
    cursor = db.cursor()
    try:
        # Fetching all version rows
        get_all_versions_query = """
            SELECT * 
            FROM version_data
            ORDER BY version DESC;
        """
        cursor.execute(get_all_versions_query)
        all_versions_rows = cursor.fetchall()

        if not all_versions_rows:
            raise ValueError("No version data found in the table!")

        # List to store the final structured data for all versions
        all_versions_data = []

        for version_row in all_versions_rows:
            version_id = version_row[0]

            # Fetching node IDs, connection IDs, and interface IDs for the specific version
            get_version_data_query = f"""
                SELECT nodes, connections, interfaces
                FROM version_data
                WHERE version = {version_id};
            """
            cursor.execute(get_version_data_query)
            version_data = cursor.fetchone()

            if not version_data:
                raise ValueError(f"No data found for version id: {version_id}")

            # Assuming version_data contains 'nodes', 'connections', and 'interfaces' as arrays of IDs
            node_ids = tuple(version_data[0]) if version_data[0] else ()
            connection_ids = tuple(version_data[1]) if version_data[1] else ()
            interface_ids = tuple(version_data[2]) if version_data[2] else ()

            # Fetching nodes and interfaces data
            get_nodes_query = f"""
                SELECT n.id, n.host, i.interface, i.ip
                FROM nodes n
                JOIN interfaces i ON n.id = i.node_id
                WHERE n.id IN {node_ids} AND i.id IN {interface_ids}
                ORDER BY n.id;
            """
            cursor.execute(get_nodes_query)
            nodes_pre = cursor.fetchall()

            # Fetching connections data
            # get_connections_query = f"""
            #     SELECT id, ip1, ip2
            #     FROM connections
            #     WHERE id IN {connection_ids};
            # """
            # cursor.execute(get_connections_query)
            connection_ids = tuple(version_data[1]) if version_data[1] else ()

            if not connection_ids:
                return {"nodes": [], "connections": []}  # Return empty result

            # Format connection_ids correctly for single or multiple values
            connection_ids_query = f"({','.join(map(str, connection_ids))})"

            get_connections_query = f"""
                        SELECT id, ip1, ip2
                        FROM connections
                        WHERE id IN {connection_ids_query};
                    """
            connections_pre = cursor.fetchall()

            # Process node/interface data
            nodes_dict = {}
            for row in nodes_pre:
                node_id, host, interface, ip = row
                if node_id not in nodes_dict:
                    nodes_dict[node_id] = {
                        "id": node_id,
                        "type": "pc",  # Assuming type is "pc" for all, adjust if necessary
                        "name": host,  # Host as the name of the node
                        "interfaces": []
                    }

                # Append each interface to the corresponding node
                nodes_dict[node_id]["interfaces"].append({
                    "ip": ip,
                    "name": interface
                })

            # Convert dictionary to list of nodes
            nodes = list(nodes_dict.values())

            # Process connections data and format into JSON
            connections = []
            for conn in connections_pre:
                conn_id, ip1, ip2 = conn
                connections.append({
                    "id": conn_id,
                    "source": ip1,
                    "target": ip2
                })

            # Store the data for each version
            all_versions_data.append({
                "version": version_id,
                "nodes": nodes,
                "connections": connections
            })

        # For debugging purposes
        print(f"All Versions Data: {all_versions_data}")

        # Return the structured data for all versions
        return all_versions_data

    finally:
        cursor.close()

def fetch_network_data_by_id(version_Id: float):
    db = database.get_connection()
    cursor = db.cursor()
    try:
        # Fetching the latest version row
        get_version_id_query = f"""
                SELECT * 
                FROM version_data
                WHERE version = {version_Id};
            """
        cursor.execute(get_version_id_query)
        get_version_id_row = cursor.fetchone()

        if not get_version_id_row:
            raise ValueError("No version data found in the table!")

        version_id = get_version_id_row[0]

        # Fetching node IDs, connection IDs, and interface IDs from the latest version
        get_version_data_query = f"""
                SELECT nodes, connections, interfaces
                FROM version_data
                WHERE version = {version_id};
            """
        cursor.execute(get_version_data_query)
        version_data = cursor.fetchone()

        if not version_data:
            raise ValueError(f"No data found for version id: {version_id}")

        # Assuming version_data contains 'nodes', 'connections', and 'interfaces' as arrays of IDs
        node_ids = tuple(version_data[0]) if version_data[0] else (-1,)
        connection_ids = tuple(version_data[1]) if version_data[1] else (-1,)
        interface_ids = tuple(version_data[2]) if version_data[2] else (-1,)

        # Fetching nodes and interfaces data
        get_nodes_query = f"""
                SELECT n.id , n.host, i.interface, i.ip
                FROM nodes n
                JOIN interfaces i ON n.id = i.node_id
                WHERE n.id IN {node_ids} AND i.id IN {interface_ids}
                ORDER BY n.id;
            """
        cursor.execute(get_nodes_query)
        nodes_pre = cursor.fetchall()


        # # Fetching connections data
        # get_connections_query = f"""
        #         SELECT id, ip1, ip2
        #         FROM connections
        #         WHERE id IN {connection_ids};
        #     """
        # cursor.execute(get_connections_query)

        connection_ids = tuple(version_data[1]) if version_data[1] else ()

        if not connection_ids:
            return {"nodes": [], "connections": []}  # Return empty result

        # Format connection_ids correctly for single or multiple values
        connection_ids_query = f"({','.join(map(str, connection_ids))})"

        get_connections_query = f"""
            SELECT id, ip1, ip2
            FROM connections
            WHERE id IN {connection_ids_query};
        """
        cursor.execute(get_connections_query)

        connections_pre = cursor.fetchall()

        print("Fetched network data successfully.")

        # Dictionary to group interfaces by node
        nodes_dict = {}

        # Process node/interface data
        for row in nodes_pre:
            node_id, host, interface, ip = row
            if node_id not in nodes_dict:
                nodes_dict[node_id] = {
                    "id": node_id,
                    "type": "pc",  # Assuming type is "pc" for all, adjust if necessary
                    "name": host,  # Host as the name of the node
                    "interfaces": []
                }

            # Append each interface to the corresponding node
            nodes_dict[node_id]["interfaces"].append({
                "ip": ip,
                "name": interface
            })

        # Convert dictionary to list of nodes
        nodes = list(nodes_dict.values())

        # Process connections data and format into JSON
        connections = []
        for conn in connections_pre:
            conn_id, ip1, ip2 = conn
            connections.append({
                "id": conn_id,
                "source": ip1,
                "target": ip2
            })

        # # For debugging purposes
        # print(f'Nodes: {nodes}')
        # print(f'Connections: {connections}')

        # Return the structured data
        return {
            "nodes": nodes,
            "connections": connections
        }
    finally:
        cursor.close()