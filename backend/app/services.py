from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from .models import EmergencyCall, CallEvent, AuditLog


def call_query():
    return select(EmergencyCall).options(
        selectinload(EmergencyCall.brigade),
        selectinload(EmergencyCall.facility),
        selectinload(EmergencyCall.clinical),
    )


def load_call(db: Session, call_id: int):
    return db.scalar(call_query().where(EmergencyCall.id == call_id))


def audit(db: Session, user_id: int | None, action: str, entity_type: str, entity_id: int | None, detail: str | None = None):
    db.add(AuditLog(user_id=user_id, action=action, entity_type=entity_type, entity_id=entity_id, detail=detail))


def add_event(db: Session, call_id: int, status: str, actor_user_id: int | None, note: str | None = None):
    db.add(CallEvent(call_id=call_id, status=status, actor_user_id=actor_user_id, note=note))


def now_utc():
    return datetime.now(timezone.utc)
