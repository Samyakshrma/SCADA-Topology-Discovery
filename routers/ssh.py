from netmiko import ConnectHandler
import re


def executeCommand(IP, command):
    device = {
        'device_type': 'cisco_ios_telnet',
        'port': 23,
        'host': IP,
        'password': 'password',
        'secret': 'password'
    }

    try:
        net_connect = ConnectHandler(**device)
        net_connect.enable()
        print(f'Connected to {IP}')

        res = net_connect.send_command(command)
        net_connect.disconnect()

        return res
    except Exception as e:
        print(e)
        return e