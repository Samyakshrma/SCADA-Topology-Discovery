from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Gauge

instrumentator = Instrumentator()

connection_metric = Gauge("number_of_connections", "Number of connections")
routers_metric = Gauge("number_of_routers", "Number of routers")
interfaces_metric = Gauge("number_of_interfaces", "Number of interfaces")
in_packet_metric = Gauge("number_of_in_packets", "number of in packets")
out_packet_metric = Gauge("number_of_out_packets", "number of out packets")
in_packet_error_metric = Gauge("number_of_in_packet_errors", "number of in packet errors")
out_packet_error_metric = Gauge("number_of_out_packet_errors", "number of out packet errors")


def init_metrics():
    return