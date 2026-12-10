"""MQTT subscriber (backend side) and command publisher."""
import json
import logging

import paho.mqtt.client as mqtt
from pydantic import ValidationError
from sqlalchemy import select

from app import config
from app.db import SessionLocal
from app.models import Machine
from app.schemas import ReadingIn
from app.services import process_reading, prune_old_readings

log = logging.getLogger("factorypulse.mqtt")
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="factorypulse-api")
connected = False
message_count = 0
PRUNE_EVERY = 200  # messages


def on_connect(c, userdata, flags, reason_code, properties):
    global connected
    connected = not reason_code.is_failure
    if connected:
        c.subscribe(config.TOPIC_READINGS, qos=1)
        log.info("MQTT connected, subscribed to %s", config.TOPIC_READINGS)
    else:
        log.error("MQTT connection refused: %s", reason_code)


def on_disconnect(c, userdata, flags, reason_code, properties):
    global connected
    connected = False
message_count = 0
PRUNE_EVERY = 200  # messages


def on_message(c, userdata, msg):
    try:
        code = msg.topic.split("/")[2]
        data = ReadingIn(**json.loads(msg.payload)).model_dump()
    except (ValueError, ValidationError, IndexError):
        log.warning("Ignoring invalid message on %s", msg.topic)
        return
    with SessionLocal() as db:
        machine = db.scalar(select(Machine).where(Machine.code == code))
        if machine is None:
            log.warning("Reading for unknown machine %s", code)
            return
        process_reading(db, machine, data)
        global message_count
        message_count += 1
        if message_count % PRUNE_EVERY == 0:
            prune_old_readings(db, config.RETENTION_HOURS)


def start():
    client.username_pw_set(config.MQTT_USER, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
    client.loop_start()


def stop():
    client.loop_stop()
    client.disconnect()


def publish_command(code: str, action: str) -> bool:
    info = client.publish(config.TOPIC_COMMAND.format(code=code), json.dumps({"action": action}), qos=1)
    return info.rc == mqtt.MQTT_ERR_SUCCESS

