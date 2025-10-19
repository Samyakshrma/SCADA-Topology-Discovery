from collections import deque
from services.discover_snmp import fetch_snmp_data
from services.ingester import Ingester

ingester = Ingester()

def discover_network():
    """
    Discover the entire network using BFS.
    
    Args:
        start_ip (str): The IP address of the starting router.
        get_router_details (function): A function that takes an IP address and returns router details.

    Returns:
        list: A list of dictionaries containing details of all discovered routers.
    """
    visited = set()  # To keep track of already queried routers
    queue = { '10.0.0.5' }
    network = []  # List to store the details of all discovered routers
    connections = set()
    count = 0

    while len(queue) > 0:
        ip = queue.pop()
        data = fetch_snmp_data(ip)

        network.append(data)
        import json

        connections_2 = data.get("connections", [])
        links = set([(min(connection['ip'], connection['source_ip']), max(connection['ip'], connection['source_ip'])) for connection in connections_2])
        visited_ips = set(data.get('internal_ips', []))
        eigrp_ips = set(data.get('external_ips', []))

        connections = set(connections.union(links)) 
        visited = set(visited).union(visited_ips)
        queue = set(queue).union(eigrp_ips) - visited

        count += 1

    ingester.ingest_network(network, connections)    
    return network
