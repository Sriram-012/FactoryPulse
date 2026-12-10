#!/bin/sh
# Creates the broker password file from env vars at start, then runs Mosquitto on localhost only.
set -e
rm -f /etc/mosquitto/passwd
mosquitto_passwd -b -c /etc/mosquitto/passwd "$MQTT_USER" "$MQTT_PASSWORD"
chown mosquitto /etc/mosquitto/passwd
exec mosquitto -c /deploy/mosquitto.conf