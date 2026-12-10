from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Alert
from app.schemas import AlertOut
from app.security import require_admin

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
def list_alerts(
    active_only: bool = False,
    machine_id: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = select(Alert).order_by(Alert.id.desc()).limit(limit)
    if active_only:
        q = q.where(Alert.resolved.is_(False))
    if machine_id:
        q = q.where(Alert.machine_id == machine_id)
    return db.scalars(q).all()


@router.post("/{alert_id}/acknowledge", response_model=AlertOut, dependencies=[Depends(require_admin)])
def acknowledge(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    return alert


@router.delete("/{alert_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
