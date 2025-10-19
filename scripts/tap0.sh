#!/bin/bash
# Script to set the default IP route using the tap0 interface

# Remove any existing default route via wlp020f3
WLP_IP=$(ip -4 addr show wlp0s20f3 | grep -oP '(?<=inet\s)\d+(\.\d+){3}')

# Check if the IP was successfully retrieved
if [ -z "$WLP_IP" ]; then
  echo "Error: Unable to retrieve IP address for wlp0s20f3 interface."
  exit 1
fi

sudo ip route del default via $WLP_IP dev wlp0s20f3

# Add a new default route using tap0
sudo ip route add default dev tap0

# Confirm the operation
if [ $? -eq 0 ]; then
  echo "Default route set via tap0."
else
  echo "Error: Failed to set default route via tap0."
  exit 1
fi
