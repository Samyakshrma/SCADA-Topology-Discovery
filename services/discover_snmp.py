import re
from typing import Dict, List, Optional, Union
import subprocess
from collections import defaultdict

class SNMPInterfaceParser:
    def __init__(self, raw_data: str):
        """
        Initialize the parser with raw SNMP data
        
        :param raw_data: Raw text data from SNMP output
        """
        self.raw_data = raw_data.strip().split('\n')
        self.interfaces = {}

    def get_base_data(self) -> dict:
        # Regular expressions to match the required fields
        hostname_pattern = r"SNMPv2-MIB::sysName\.0 = STRING: (.+)"
        sysdescr_pattern = r"SNMPv2-MIB::sysDescr\.0 = STRING: (.+)"
        uptime_pattern = r"DISMAN-EVENT-MIB::sysUpTimeInstance = Timeticks: \(\d+\) (.+)"

        # Initialize result dictionary with None values
        result = {
            "hostname": None,
            "systemDescription": None,
            "uptime": None,
        }

        # Iterate through each string in self.raw_data
        for line in self.raw_data:
            if result["hostname"] is None:  # Check if hostname has not been found yet
                hostname_match = re.search(hostname_pattern, line)
                if hostname_match:
                    result["hostname"] = hostname_match.group(1)

            if result["systemDescription"] is None:  # Check if systemDescription has not been found yet
                sysdescr_match = re.search(sysdescr_pattern, line)
                if sysdescr_match:
                    result["systemDescription"] = sysdescr_match.group(1)

            if result["uptime"] is None:  # Check if uptime has not been found yet
                uptime_match = re.search(uptime_pattern, line)
                if uptime_match:
                    result["uptime"] = uptime_match.group(1)

            # Break early if all values are found
            if all(value is not None for value in result.values()):
                break

        return result

    def extract_number_of_interfaces(self) -> int:
        """
        Extract the total number of interfaces
        
        :return: Number of interfaces
        """
        for line in self.raw_data:
            if 'IF-MIB::ifNumber.0' in line:
                match = re.search(r'INTEGER: (\d+)', line)
                return int(match.group(1)) if match else 0
        return 0

    def get_interface_indices(self) -> List[int]:
        """
        Extract interface indices
        
        :return: List of interface indices
        """
        indices = []
        for line in self.raw_data:
            if 'IF-MIB::ifIndex.' in line:
                match = re.search(r'ifIndex\.(\d+) = INTEGER: (\d+)', line)
                if match:
                    indices.append(int(match.group(2)))
        return sorted(indices)

    def fetch_interface_descriptions(self) -> Dict[int, Dict[str, str]]:
        """
        Fetch descriptions for each interface
        
        :return: Dictionary of interface descriptions
        """
        descriptions = {}
        for line in self.raw_data:
            if 'IF-MIB::ifDescr.' in line:
                match = re.search(r'ifDescr\.(\d+) = STRING: (.+)', line)
                if match:
                    index = int(match.group(1))
                    descriptions[index] = {'name': match.group(2)}
        return descriptions

    def fetch_mac_addresses(self, descriptions: Dict[int, Dict[str, str]]) -> Dict[int, Dict[str, Optional[str]]]:
        """
        Fetch MAC addresses for each interface
        
        :param descriptions: Dictionary of interface descriptions
        :return: Updated dictionary with MAC addresses
        """
        for line in self.raw_data:
            if 'IF-MIB::ifPhysAddress.' in line:
                match = re.search(r'ifPhysAddress\.(\d+) = STRING: (.+)', line)
                if match:
                    index = int(match.group(1))
                    mac = match.group(2).strip()
                    if index in descriptions:
                        descriptions[index]['mac'] = mac if mac else None
        return descriptions

    def fetch_interface_statuses(self, descriptions: Dict[int, Dict[str, Union[str, None]]]) -> Dict[int, Dict[str, str]]:
        """
        Fetch admin and operational statuses for each interface
        
        :param descriptions: Dictionary of interface descriptions
        :return: Updated dictionary with statuses
        """
        status_map = {'up(1)': 'UP', 'down(2)': 'DOWN'}
        
        for line in self.raw_data:
            if 'IF-MIB::ifAdminStatus.' in line:
                match = re.search(r'ifAdminStatus\.(\d+) = INTEGER: (.+)', line)
                if match:
                    index = int(match.group(1))
                    admin_status = status_map.get(match.group(2), 'UNKNOWN')
                    if index in descriptions:
                        descriptions[index]['adminStatus'] = admin_status

            if 'IF-MIB::ifOperStatus.' in line:
                match = re.search(r'ifOperStatus\.(\d+) = INTEGER: (.+)', line)
                if match:
                    index = int(match.group(1))
                    oper_status = status_map.get(match.group(2), 'UNKNOWN')
                    if index in descriptions:
                        descriptions[index]['operationalStatus'] = oper_status

        return descriptions

    # def fetch_interface_ips_and_connections(self, descriptions: Dict[int, Dict[str, str]]) -> Dict[int, Dict[str, str]]:
    #     """
    #     Fetch IP addresses and connections for interfaces
        
    #     :param descriptions: Dictionary of interface descriptions
    #     :return: Updated dictionary with IPs and connections
    #     """
    #     ips = {}
    #     connections = {}

    #     # First, collect IP addresses
    #     for line in self.raw_data:
    #         if 'SNMPv2-SMI::mib-2.3.1.1.3.' in line:
    #             match = re.search(r'mib-2\.3\.1\.1\.3\.\d+\.1\.(\d+(?:\.\d+)*) = IpAddress: (.+)', line)
    #             if match:
    #                 addr = match.group(2)
    #                 ips[addr] = 1

    #     # Map IPs to interfaces
    #     for index, data in descriptions.items():
    #         for line in self.raw_data:
    #             if f'SNMPv2-SMI::mib-2.3.1.1.3.{index}.' in line:
    #                 match = re.search(r'= IpAddress: (.+)', line)
    #                 if match:
    #                     data['ip'] = match.group(1)

    #     # Find connections
    #     for line in self.raw_data:
    #         if 'SNMPv2-SMI::mib-2.3.1.1.3.' in line:
    #             match = re.search(r'IpAddress: (\d+\.\d+\.\d+\.\d+)', line)
    #             if match:
    #                 ip = match.group(1)
    #                 for line2 in self.raw_data:
    #                     if f'SNMPv2-SMI::mib-2.3.1.1.3.' in line2 and ip not in line2:
    #                         connection_match = re.search(r'IpAddress: (\d+\.\d+\.\d+\.\d+)', line2)
    #                         if connection_match:
    #                             connection_ip = connection_match.group(1)
    #                             if ip != connection_ip:
    #                                 connections[ip] = connection_ip

    #     # Add connections to the result
    #     result = {**descriptions, 'connections': connections}
    #     return result

    def get_metrics(self) -> Dict[str, int]:
        metrics_sum = defaultdict(int)
        pattern = r"IF-MIB::(\w+)\.\d+ = Counter32: (\d+)"

        for line in self.raw_data:
            match = re.match(pattern, line)

            if match:
                metric_name, value = match.groups()
                metrics_sum[metric_name] += int(value)
            
        return metrics_sum

    def fetch_interface_ips_and_connections(self, descriptions: Dict[int, Dict[str, str]]) -> Dict[int, Dict[str, str]]:
        """
        Fetch IP addresses and connections for interfaces based on IP-MIB data format.
        
        :param descriptions: Dictionary of interface descriptions
        :return: Updated dictionary with IPs and connections
        """
        ip_to_index = {}  # Maps IP addresses to interface indices
        index_to_ip = {}  # Maps interface indices to their IP addresses
        connections = []

        # First, collect IP addresses and map them to interface indices
        for line in self.raw_data:
            if 'IP-MIB::ipAdEntAddr.' in line:
                match = re.search(r'IP-MIB::ipAdEntAddr\.(\d+\.\d+\.\d+\.\d+) = IpAddress: (\d+\.\d+\.\d+\.\d+)', line)
                if match:
                    ip_address = match.group(2)
                    ip_to_index[ip_address] = None  # Initialize with no index assigned yet

        # Map the IP addresses to their respective interface indices
        for line in self.raw_data:
            if 'IP-MIB::ipAdEntIfIndex.' in line:
                match = re.search(r'IP-MIB::ipAdEntIfIndex\.(\d+\.\d+\.\d+\.\d+) = INTEGER: (\d+)', line)
                if match:
                    ip_address = match.group(1)
                    interface_index = int(match.group(2))
                    if ip_address in ip_to_index:
                        ip_to_index[ip_address] = interface_index
                        if interface_index not in index_to_ip:
                            index_to_ip[interface_index] = []
                        index_to_ip[interface_index] = ip_address

        # Now, update the descriptions with the IPs for each interface
        for index, data in descriptions.items():
            if index in index_to_ip:
                data['ip'] = index_to_ip[index]

        # Find Connections
        # Collect MAC addresses and their associated network information
        for line in self.raw_data:
            if 'IP-MIB::ipNetToMediaNetAddress.' in line:
                net_match = re.search(r'IP-MIB::ipNetToMediaNetAddress\.(\d+)\.(\d+\.\d+\.\d+\.\d+) = IpAddress: (\d+\.\d+\.\d+\.\d+)', line)
                if net_match:
                    interface_index = int(net_match.group(1))
                    network_ip = net_match.group(3)
                    
                    # Find the corresponding MAC address
                    mac_line = next((l for l in self.raw_data if 
                        f'IP-MIB::ipNetToMediaPhysAddress.{interface_index}.{network_ip}' in l), None)
                    
                    if mac_line:
                        mac_match = re.search(r'= STRING: ([\w:]+)', mac_line)
                        if mac_match:
                            mac_address = mac_match.group(1)
                            
                            # Find connection type (dynamic/static)
                            type_line = next((l for l in self.raw_data if 
                                f'IP-MIB::ipNetToMediaType.{interface_index}.{network_ip}' in l), None)
                            
                            connection_type = 'unknown'
                            if type_line:
                                type_match = re.search(r'= INTEGER: (\w+)\(\d+\)', type_line)
                                if type_match:
                                    connection_type = type_match.group(1)
                            
                            # Create connection entry
                            connection = {
                                'ip': network_ip,
                                'type': connection_type
                            }
                            
                            # Add source interface information if available
                            if interface_index in index_to_ip:
                                connection['source_ip'] = index_to_ip[interface_index]
                                if connection['source_ip'] == connection['ip']:
                                    continue
                            
                            connections.append(connection)

        # Add connections to the result
        result = {**descriptions, 'connections': connections, "internal_ips": list(ip_to_index.keys()), 'external_ips': [connection['ip'] for connection in connections]}
        return result

    def parse(self) -> Dict:
        """
        Main parsing method to process all SNMP data
        
        :return: Fully processed interface data
        """
        base_data = self.get_base_data()
        result = {
            'totalInterfaces': self.extract_number_of_interfaces(),
            'indices': self.get_interface_indices(),
            'interfaces': self.fetch_interface_ips_and_connections(
                self.fetch_interface_statuses(
                    self.fetch_mac_addresses(
                        self.fetch_interface_descriptions()
                    )
                )
            ),
            'host_name' : base_data['hostname'],
            'systemDescription' : base_data['systemDescription'],
            'uptime': base_data['uptime'],
            'metrics': self.get_metrics()
        }
        result['connections'] = result['interfaces']['connections']
        result['internal_ips'] = result['interfaces']['internal_ips']
        result['external_ips'] = result['interfaces']['external_ips']
        del result['interfaces']['connections']
        del result['interfaces']['internal_ips']
        del result['interfaces']['external_ips']
        return result

def get_snmp_data():
    with open('/home/agarwalvivek29/infra-1708/snmp_walk_py.txt', 'r') as file:
        filecontents = file.read()
        return filecontents

def fetch_snmp_data(ip):
    print(ip)
    result = subprocess.run(f"snmpwalk -v3 -u adminUser -l authPriv -a SHA -A AdminPass123 -x AES -X PrivPass123 {ip} 1.3.6.1.2.1 > /home/agarwalvivek29/infra-1708/snmp_walk_py.txt", shell=True)
    if result.returncode !=0:
        print(result.stderr)

    snmp_data = get_snmp_data()
    
    parser = SNMPInterfaceParser(snmp_data)
    parsed_result = parser.parse()

    # Pretty print the result
    import json
    print(json.dumps(parsed_result, indent=4))
    return parsed_result

    # return parsed_result

# fetch_snmp_data('10.0.1.5')

# Output - v0
# {
#     "totalInterfaces": 7,
#     "indices": [
#         1,
#         2,
#         3,
#         4,
#         5,
#         6,
#         8
#     ],
#     "interfaces": {
#         "1": {
#             "name": "FastEthernet0/0",
#             "mac": "c2:1:93:8b:0:0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "192.168.205.61"
#         },
#         "2": {
#             "name": "FastEthernet0/1",
#             "mac": "c2:1:93:8b:0:1",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.1.8"
#         },
#         "3": {
#             "name": "Serial1/0",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "4": {
#             "name": "Serial1/1",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "5": {
#             "name": "Serial1/2",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "6": {
#             "name": "Serial1/3",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "8": {
#             "name": "Null0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP"
#         },
#         "connections": {
#             "10.0.0.1": "10.0.1.8",
#             "10.0.0.5": "10.0.1.8",
#             "192.168.205.61": "10.0.1.8",
#             "10.0.1.5": "10.0.1.8",
#             "10.0.1.8": "10.0.1.5"
#         }
#     }
# }

# Output v1
# {
#     "totalInterfaces": 7,
#     "indices": [
#         1,
#         2,
#         3,
#         4,
#         5,
#         6,
#         8
#     ],
#     "interfaces": {
#         "1": {
#             "name": "FastEthernet0/0",
#             "mac": "c2:1:93:8b:0:0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.0.5"
#         },
#         "2": {
#             "name": "FastEthernet0/1",
#             "mac": "c2:1:93:8b:0:1",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.1.8"
#         },
#         "3": {
#             "name": "Serial1/0",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "4": {
#             "name": "Serial1/1",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "5": {
#             "name": "Serial1/2",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "6": {
#             "name": "Serial1/3",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "8": {
#             "name": "Null0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP"
#         },
#         "connections": [
#             {
#                 "ip": "10.0.0.1",
#                 "mac": "8e:47:df:20:ce:83",
#                 "interface_index": 1,
#                 "type": "dynamic",
#                 "source_ip": "10.0.0.5"
#             },
#             {
#                 "ip": "192.168.205.61",
#                 "mac": "8e:47:df:20:ce:83",
#                 "interface_index": 1,
#                 "type": "dynamic",
#                 "source_ip": "10.0.0.5"
#             },
#             {
#                 "ip": "10.0.1.5",
#                 "mac": "c2:2:71:30:0:0",
#                 "interface_index": 2,
#                 "type": "dynamic",
#                 "source_ip": "10.0.1.8"
#             }
#         ],
#         "internal_ips": [
#             "10.0.0.5",
#             "10.0.1.8"
#         ],
#         "external_ips": [
#             "10.0.0.1",
#             "192.168.205.61",
#             "10.0.1.5"
#         ]
#     }
# }

# Output v2

# {
#     "totalInterfaces": 24,
#     "indices": [
#         1,
#         2,
#         3,
#         4,
#         5,
#         6,
#         7,
#         8,
#         9,
#         10,
#         11,
#         12,
#         13,
#         14,
#         15,
#         16,
#         17,
#         18,
#         19,
#         20,
#         21,
#         22,
#         24,
#         25
#     ],
#     "interfaces": {
#         "1": {
#             "name": "FastEthernet0/0",
#             "mac": "c2:2:71:30:0:0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.1.5"
#         },
#         "2": {
#             "name": "FastEthernet0/1",
#             "mac": "c2:2:71:30:0:1",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.2.1"
#         },
#         "3": {
#             "name": "FastEthernet1/0",
#             "mac": "c2:2:10:94:f1:0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP",
#             "ip": "10.0.3.6"
#         },
#         "4": {
#             "name": "FastEthernet1/1",
#             "mac": "c2:2:10:94:f1:1",
#             "adminStatus": "UP",
#             "operationalStatus": "UP"
#         },
#         "5": {
#             "name": "FastEthernet1/2",
#             "mac": "c2:2:10:94:f1:2",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "6": {
#             "name": "FastEthernet1/3",
#             "mac": "c2:2:10:94:f1:3",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "7": {
#             "name": "FastEthernet1/4",
#             "mac": "c2:2:10:94:f1:4",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "8": {
#             "name": "FastEthernet1/5",
#             "mac": "c2:2:10:94:f1:5",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "9": {
#             "name": "FastEthernet1/6",
#             "mac": "c2:2:10:94:f1:6",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "10": {
#             "name": "FastEthernet1/7",
#             "mac": "c2:2:10:94:f1:7",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "11": {
#             "name": "FastEthernet1/8",
#             "mac": "c2:2:10:94:f1:8",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "12": {
#             "name": "FastEthernet1/9",
#             "mac": "c2:2:10:94:f1:9",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "13": {
#             "name": "FastEthernet1/10",
#             "mac": "c2:2:10:94:f1:a",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "14": {
#             "name": "FastEthernet1/11",
#             "mac": "c2:2:10:94:f1:b",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "15": {
#             "name": "FastEthernet1/12",
#             "mac": "c2:2:10:94:f1:c",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "16": {
#             "name": "FastEthernet1/13",
#             "mac": "c2:2:10:94:f1:d",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "17": {
#             "name": "FastEthernet1/14",
#             "mac": "c2:2:10:94:f1:e",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "18": {
#             "name": "FastEthernet1/15",
#             "mac": "c2:2:10:94:f1:f",
#             "adminStatus": "UP",
#             "operationalStatus": "DOWN"
#         },
#         "19": {
#             "name": "Serial2/0",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "20": {
#             "name": "Serial2/1",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "21": {
#             "name": "Serial2/2",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "22": {
#             "name": "Serial2/3",
#             "adminStatus": "DOWN",
#             "operationalStatus": "DOWN"
#         },
#         "24": {
#             "name": "Null0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP"
#         },
#         "25": {
#             "name": "Vlan1",
#             "mac": "c2:2:71:30:0:0",
#             "adminStatus": "UP",
#             "operationalStatus": "UP"
#         },
#         "connections": [
#             {
#                 "ip": "10.0.1.8",
#                 "mac": "c2:1:93:8b:0:1",
#                 "interface_index": 1,
#                 "type": "dynamic",
#                 "source_ip": "10.0.1.5"
#             },
#             {
#                 "ip": "10.0.2.19",
#                 "mac": "c2:3:1d:f7:0:0",
#                 "interface_index": 2,
#                 "type": "dynamic",
#                 "source_ip": "10.0.2.1"
#             },
#             {
#                 "ip": "10.0.3.2",
#                 "mac": "c2:4:1e:26:0:0",
#                 "interface_index": 3,
#                 "type": "dynamic",
#                 "source_ip": "10.0.3.6"
#             }
#         ],
#         "internal_ips": [
#             "10.0.1.5",
#             "10.0.2.1",
#             "10.0.3.6"
#         ],
#         "external_ips": [
#             "10.0.1.8",
#             "10.0.2.19",
#             "10.0.3.2"
#         ]
#     },
#     "hostname": "R2",
#     "systemDescription": "Cisco IOS Software, 3700 Software (C3725-ADVENTERPRISEK9-M), Version 12.4(15)T14, RELEASE SOFTWARE (fc2)",
#     "uptime": "14:35:29.85",
#     "metrics": {
#         "ifInOctets": 7154513,
#         "ifInUcastPkts": 29405,
#         "ifInNUcastPkts": 27289,
#         "ifInDiscards": 0,
#         "ifInErrors": 0,
#         "ifInUnknownProtos": 0,
#         "ifOutOctets": 8293217,
#         "ifOutUcastPkts": 39998,
#         "ifOutNUcastPkts": 14225,
#         "ifOutDiscards": 0,
#         "ifOutErrors": 0,
#         "ifInMulticastPkts": 0,
#         "ifInBroadcastPkts": 27315,
#         "ifOutMulticastPkts": 0,
#         "ifOutBroadcastPkts": 14236
#     }
# }
