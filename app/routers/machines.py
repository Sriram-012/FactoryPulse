from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Machine, Reading
from app.schemas import MachineIn, MachineOut, MachineUpdate, ReadingOut
from app.security import require_admin

router = APIRouter(prefix="/api/machines", tags=["machines"])
OFFLINE_AFTER_SECONDS = 30  # simulator may publish every 10 s on the free tier


def latest_reading(db: Session, machine_id: int):
    return db.scalar(
        select(Reading).where(Reading.machine_id == machine_id).order_by(Reading.id.desc()).limit(1)
    )


def to_out(db: Session, m: Machine) -> MachineOut:
    out = MachineOut.model_validate(m)
    last = latest_reading(db, m.id)
    out.latest_reading = ReadingOut.model_validate(last) if last else None
    if last is None:
        out.status = "offline"
    else:
        ts = last.created_at if last.created_at.tzinfo else last.created_at.replace(tzinfo=timezone.utc)
        if (datetime.now(timezone.utc) - ts).total_seconds() > OFFLINE_AFTER_SECONDS:
            out.status = "offline"
    return out


def get_or_404(db: Session, machine_id: int) -> Machine:
    m = db.get(Machine, machine_id)
    if m is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return m


@router.get("", response_model=list[MachineOut])
def list_machines(db: Session = Depends(get_db)):
    return [to_out(db, m) for m in db.scalars(select(Machine).order_by(Machine.id))]


@router.get("/{machine_id}", response_model=MachineOut)
def get_machine(machine_id: int, db: Session = Depends(get_db)):
    return to_out(db, get_or_404(db, machine_id))


@router.post("", response_model=MachineOut, status_code=201, dependencies=[Depends(require_admin)])
def create_machine(body: MachineIn, db: Session = Depends(get_db)):
    m = Machine(**body.model_dump())
    db.add(m)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Machine code already exists")
    return to_out(db, m)


@router.put("/{machine_id}", response_model=MachineOut, dependencies=[Depends(require_admin)])
def update_machine(machine_id: int, body: MachineUpdate, db: Session = Depends(get_db)):
    m = get_or_404(db, machine_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(m, key, value)
    db.commit()
    return to_out(db, m)


@router.delete("/{machine_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_machine(machine_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, machine_id))
    db.commit()


@router.get("/{machine_id}/readings", response_model=list[ReadingOut])
def machine_readings(machine_id: int, limit: int = Query(60, ge=1, le=500), db: Session = Depends(get_db)):
    get_or_404(db, machine_id)
    rows = db.scalars(
        select(Reading).where(Reading.machine_id == machine_id).order_by(Reading.id.desc()).limit(limit)
    ).all()
    return list(reversed(rows))

