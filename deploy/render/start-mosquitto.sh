#!/bin/sh
# Creates the broker password file from env vars at start, then runs Mosquitto on localhost only.
set -e
umask 077
rm -f /tmp/mosquitto.passwd
mosquitto_passwd -b -c /tmp/mosquitto.passwd "$MQTT_USER" "$MQTT_PASSWORD"
exec mosquitto -c /deploy/mosquitto.conf