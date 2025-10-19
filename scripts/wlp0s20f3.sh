#!/bin/bash
# Script to set the default IP route using the wlp0s20f3 interface

# Get the current IP address of the wlp0s20f3 interface
WLP_IP=$(ip -4 addr show wlp0s20f3 | grep -oP '(?<=inet\s)\d+(\.\d+){3}')

# Check if the IP was successfully retrieved
if [ -z "$WLP_IP" ]; then
  echo "Error: Unable to retrieve IP address for wlp0s20f3 interface."
  exit 1
fi

# Remove any existing default route via wlp0s20f3
sudo ip route del default dev tap0 2>/dev/null

echo $(ip route)
# Add a new default route using wlp0s20f3
# sudo ip route add default via $WLP_IP dev wlp0s20f3

# Confirm the operation
if [ $? -eq 0 ]; then
  echo "Default route set via wlp0s20f3 ($WLP_IP)."
else
  echo "Error: Failed to set default route via wlp0s20f3."
  exit 1
fi
