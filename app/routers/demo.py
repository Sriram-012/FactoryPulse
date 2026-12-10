"""Public demo actions (rate limited). They send MQTT commands to the simulator."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import mqtt_client
from app.db import get_db
from app.models import Machine
from app.security import demo_rate_limit

router = APIRouter(prefix="/api/demo", tags=["demo"], dependencies=[Depends(demo_rate_limit)])


def _send(machine_id: int, action: str, db: Session):
    m = db.get(Machine, machine_id)
    if m is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    if not mqtt_client.publish_command(m.code, action):
        raise HTTPException(status_code=503, detail="MQTT broker unavailable")
    return {"machine": m.code, "command": action, "sent": True}


@router.post("/machines/{machine_id}/overheat")
def overheat(machine_id: int, db: Session = Depends(get_db)):
    """Make the simulated machine overheat for about 30 seconds."""
    return _send(machine_id, "overheat", db)


@router.post("/machines/{machine_id}/cooldown")
def cooldown(machine_id: int, db: Session = Depends(get_db)):
    return _send(machine_id, "cooldown", db)
