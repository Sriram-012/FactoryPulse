"""Simulated machines publishing readings over MQTT.
All data produced here is SIMULATED; no real equipment is connected."""
import json
import os
import random
import time

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER", "")
PASSWORD = os.getenv("MQTT_PASSWORD", "")
INTERVAL = float(os.getenv("SIM_INTERVAL", "2"))
OVERHEAT_SECONDS = 30
MACHINES = ["M-001", "M-002", "M-003", "M-004", "M-005"]

# Normal operating centre of each sensor, per machine.
BASE = {m: (55 + i * 3, 2.0 + i * 0.3, 5.0 + i * 0.2) for i, m in enumerate(MACHINES)}
overheat_until = {m: 0.0 for m in MACHINES}


def make_reading(code: str, now: float) -> dict:
    temp, vib, pres = BASE[code]
    reading = {
        "temperature": round(random.gauss(temp, 1.5), 2),
        "vibration": round(abs(random.gauss(vib, 0.2)), 2),
        "pressure": round(random.gauss(pres, 0.15), 2),
        "simulated": True,
    }
    if now < overheat_until[code]:
        reading["temperature"] = round(random.uniform(97, 108), 2)
        reading["vibration"] = round(random.uniform(5.5, 6.5), 2)
    return reading


def on_connect(client, userdata, flags, reason_code, properties):
    print("Simulator connected:", reason_code, flush=True)
    client.subscribe("factorypulse/machines/+/command", qos=1)


def on_message(client, userdata, msg):
    try:
        code = msg.topic.split("/")[2]
        action = json.loads(msg.payload).get("action")
    except (ValueError, IndexError, AttributeError):
        return
    if code not in overheat_until:
        return
    if action == "overheat":
        overheat_until[code] = time.time() + OVERHEAT_SECONDS
    elif action == "cooldown":
        overheat_until[code] = 0.0
    print("Command", action, "for", code, flush=True)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="factorypulse-simulator")
    client.username_pw_set(USER, PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(1, 30)
    client.connect_async(HOST, PORT)
    client.loop_start()
    while True:
        now = time.time()
        for code in MACHINES:
            payload = json.dumps(make_reading(code, now))
            client.publish(f"factorypulse/machines/{code}/readings", payload, qos=1)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
