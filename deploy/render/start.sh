#!/bin/sh
# Single-user launcher for Render Free: runs Mosquitto (127.0.0.1 only),
# FastAPI (0.0.0.0:$PORT), and the simulator under the container's unprivileged user.
set -eu

umask 077
rm -f /tmp/mosquitto.passwd
mosquitto_passwd -b -c /tmp/mosquitto.passwd "${MQTT_USER:-factorypulse}" "${MQTT_PASSWORD:?MQTT_PASSWORD is required}"

mosquitto -c /deploy/mosquitto.conf &
MOSQ_PID=$!

# Wait briefly for local Mosquitto to listen before starting API and simulator.
python -c "
import socket, time
for _ in range(50):
    try:
        with socket.create_connection(('127.0.0.1', 1883), timeout=0.2):
            break
    except OSError:
        time.sleep(0.1)
"

python -m simulator.simulator &
SIM_PID=$!

uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-10000}" \
    --proxy-headers \
    --forwarded-allow-ips="*" &
API_PID=$!

shutdown() {
    kill -TERM "$API_PID" "$SIM_PID" "$MOSQ_PID" 2>/dev/null || true
    wait "$API_PID" 2>/dev/null || true
    wait "$SIM_PID" 2>/dev/null || true
    wait "$MOSQ_PID" 2>/dev/null || true
    exit 0
}

trap shutdown TERM INT

# Exit if the API process exits so Render restarts the container.
set +e
wait "$API_PID"
STATUS=$?
kill -TERM "$SIM_PID" "$MOSQ_PID" 2>/dev/null || true
wait "$SIM_PID" "$MOSQ_PID" 2>/dev/null || true
exit "$STATUS"
