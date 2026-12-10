"""Stores a reading, runs fault detection and raises/resolves alerts."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import rules
from app.models import Alert, Machine, Reading


def process_reading(db: Session, machine: Machine, data: dict) -> Reading:
    reading = Reading(machine_id=machine.id, **data)
    db.add(reading)

    levels = rules.evaluate(data)
    for sensor, level in levels.items():
        open_alert = db.scalar(
            select(Alert).where(
                Alert.machine_id == machine.id, Alert.sensor == sensor, Alert.resolved.is_(False)
            )
        )
        if level == "normal":
            if open_alert:
                open_alert.resolved = True
            continue
        # Create a new alert, or escalate an existing warning to critical.
        if open_alert and (open_alert.severity == level or level == "warning"):
            continue
        if open_alert:
            open_alert.resolved = True
        unit, warn, crit = rules.THRESHOLDS[sensor]
        limit = crit if level == "critical" else warn
        db.add(
            Alert(
                machine_id=machine.id,
                sensor=sensor,
                severity=level,
                value=data[sensor],
                message=f"Maintenance required: {sensor} {data[sensor]:.1f} {unit} "
                f"exceeded {level} limit of {limit} {unit}",
            )
        )
    machine.status = rules.machine_status(levels)
    db.commit()
    return reading


def prune_old_readings(db: Session, hours: int) -> int:
    """Delete readings older than `hours` to keep the free database small."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    result = db.execute(delete(Reading).where(Reading.created_at < cutoff))
    db.commit()
    return result.rowcount
