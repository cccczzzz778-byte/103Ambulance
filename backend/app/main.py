from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import asynccontextmanager
import csv
import io
from datetime import datetime, timedelta, timezone
import secrets
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .db import Base, engine, get_db, SessionLocal
from .deps import get_current_user, require_roles
from .models import (
    User, UserRole, Brigade, BrigadeStatus, Facility, EmergencyCall, CallStatus,
    CallEvent, ClinicalData, GPSPoint, AuditLog,
)
from .schemas import (
    LoginRequest, TokenOut, UserOut, UserCreate, UserPasswordReset,
    BrigadeCreate, BrigadeOut, FacilityCreate, FacilityOut,
    CallCreate, AssignBrigade, StatusChange, ClinicalUpsert, CallOut, EventOut,
    GPSUpdate, GPSPointOut, DashboardSummary, TVDashboard, TVCallOut,
    AnalyticsOut, AuditOut,
)
from .security import hash_password, verify_password, create_access_token, decode_access_token
from .services import call_query, load_call, audit, add_event, now_utc
from .realtime import manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.SEED_DEMO:
        with SessionLocal() as db:
            seed_demo_data(db)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="103 shoshilinch tibbiy yordam chaqiruvlari, brigada, DPM va real-time monitoring tizimi",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ACTIVE_STATUSES = {
    CallStatus.NEW.value, CallStatus.ASSIGNED.value, CallStatus.EN_ROUTE.value,
    CallStatus.ARRIVED.value, CallStatus.PATIENT_ACCEPTED.value,
    CallStatus.TO_FACILITY.value, CallStatus.HANDED_OVER.value,
}

TRANSITIONS = {
    CallStatus.NEW.value: {CallStatus.ASSIGNED.value, CallStatus.CANCELLED.value},
    CallStatus.ASSIGNED.value: {CallStatus.EN_ROUTE.value, CallStatus.CANCELLED.value},
    CallStatus.EN_ROUTE.value: {CallStatus.ARRIVED.value, CallStatus.CANCELLED.value},
    CallStatus.ARRIVED.value: {CallStatus.PATIENT_ACCEPTED.value, CallStatus.CANCELLED.value},
    CallStatus.PATIENT_ACCEPTED.value: {CallStatus.TO_FACILITY.value, CallStatus.CANCELLED.value},
    CallStatus.TO_FACILITY.value: {CallStatus.HANDED_OVER.value},
    CallStatus.HANDED_OVER.value: {CallStatus.COMPLETED.value},
    CallStatus.COMPLETED.value: set(),
    CallStatus.CANCELLED.value: set(),
}


def seed_demo_data(db: Session):
    if db.scalar(select(User).limit(1)):
        return

    facilities = [
        Facility(name="Respublika shoshilinch tibbiy yordam ilmiy markazi Buxoro filiali", short_name="RShTYIM Buxoro"),
        Facility(name="Buxoro viloyat ko‘p tarmoqli tibbiyot markazi", short_name="BVKTTM"),
        Facility(name="Buxoro shahar tibbiyot birlashmasi", short_name="BShTB"),
    ]
    brigades = [
        Brigade(code="01", vehicle_plate="80 103 A01", station_name="Buxoro shahar"),
        Brigade(code="02", vehicle_plate="80 103 A02", station_name="Buxoro shahar"),
        Brigade(code="03", vehicle_plate="80 103 A03", station_name="Kogon"),
        Brigade(code="04", vehicle_plate="80 103 A04", station_name="Romitan"),
    ]
    db.add_all(facilities + brigades)
    db.flush()

    demo_users = [
        User(username="admin", full_name="Super Administrator", password_hash=hash_password("Admin103!"), role=UserRole.SUPER_ADMIN.value),
        User(username="dispatcher", full_name="Markaziy dispetcher", password_hash=hash_password("Dispatch103!"), role=UserRole.DISPATCHER.value),
        User(username="brigade01", full_name="01-brigada shifokori", password_hash=hash_password("Brigade103!"), role=UserRole.BRIGADE.value, brigade_id=brigades[0].id),
        User(username="dpm1", full_name="DPM qabul operatori", password_hash=hash_password("Dpm103!"), role=UserRole.FACILITY_OPERATOR.value, facility_id=facilities[0].id),
        User(username="manager", full_name="Rahbariyat", password_hash=hash_password("Manager103!"), role=UserRole.MANAGEMENT.value),
        User(username="tv", full_name="TV monitoring", password_hash=hash_password("Tv103!"), role=UserRole.TV.value),
    ]
    db.add_all(demo_users)
    db.commit()


@app.get("/health")
def health():
    return {"ok": True, "service": settings.APP_NAME, "env": settings.APP_ENV}


# -------------------- AUTH --------------------
@app.post("/api/v1/auth/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Login yoki parol noto‘g‘ri")
    user.last_login_at = now_utc()
    audit(db, user.id, "LOGIN", "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id, user.role), user=user)


@app.get("/api/v1/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


# -------------------- USERS / ADMIN --------------------
@app.get("/api/v1/users", response_model=list[UserOut])
def users_list(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)),
):
    return db.scalars(select(User).order_by(User.username)).all()


@app.post("/api/v1/users", response_model=UserOut)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)),
):
    if payload.role == UserRole.BRIGADE and not payload.brigade_id:
        raise HTTPException(422, "Brigada foydalanuvchisiga brigade_id kerak")
    if payload.role == UserRole.FACILITY_OPERATOR and not payload.facility_id:
        raise HTTPException(422, "DPM operatoriga facility_id kerak")
    obj = User(
        username=payload.username.strip().lower(), full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password), role=payload.role.value,
        brigade_id=payload.brigade_id, facility_id=payload.facility_id,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Bu login band") from exc
    audit(db, user.id, "CREATE_USER", "user", obj.id, obj.username)
    db.commit()
    db.refresh(obj)
    return obj


@app.post("/api/v1/users/{user_id}/reset-password")
def reset_password(
    user_id: int, payload: UserPasswordReset,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Foydalanuvchi topilmadi")
    target.password_hash = hash_password(payload.password)
    audit(db, user.id, "RESET_PASSWORD", "user", target.id)
    db.commit()
    return {"ok": True}


# -------------------- BRIGADES --------------------
@app.get("/api/v1/brigades", response_model=list[BrigadeOut])
def list_brigades(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return db.scalars(select(Brigade).where(Brigade.active == True).order_by(Brigade.code)).all()  # noqa: E712


@app.post("/api/v1/brigades", response_model=BrigadeOut)
def create_brigade(
    payload: BrigadeCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)),
):
    obj = Brigade(code=payload.code.strip(), vehicle_plate=payload.vehicle_plate, station_name=payload.station_name)
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Brigada kodi mavjud") from exc
    audit(db, user.id, "CREATE_BRIGADE", "brigade", obj.id, obj.code)
    db.commit(); db.refresh(obj)
    return obj


# -------------------- FACILITIES --------------------
@app.get("/api/v1/facilities", response_model=list[FacilityOut])
def list_facilities(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return db.scalars(select(Facility).where(Facility.active == True).order_by(Facility.name)).all()  # noqa: E712


@app.post("/api/v1/facilities", response_model=FacilityOut)
def create_facility(
    payload: FacilityCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)),
):
    obj = Facility(name=payload.name.strip(), short_name=payload.short_name, address=payload.address, phone=payload.phone)
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "DPM nomi mavjud") from exc
    audit(db, user.id, "CREATE_FACILITY", "facility", obj.id, obj.name)
    db.commit(); db.refresh(obj)
    return obj


# -------------------- CALL PERMISSIONS --------------------
def ensure_call_access(user: User, call: EmergencyCall, write: bool = False):
    if user.role in {UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value}:
        return
    if not write and user.role == UserRole.MANAGEMENT.value:
        return
    if user.role == UserRole.BRIGADE.value and user.brigade_id and call.brigade_id == user.brigade_id:
        return
    if user.role == UserRole.FACILITY_OPERATOR.value and user.facility_id and call.facility_id == user.facility_id:
        return
    raise HTTPException(403, "Bu chaqiruvga ruxsat yo‘q")


def filtered_calls_for_user(db: Session, user: User, status: str | None = None):
    q = call_query().order_by(EmergencyCall.created_at.desc())
    if user.role == UserRole.BRIGADE.value:
        q = q.where(EmergencyCall.brigade_id == user.brigade_id)
    elif user.role == UserRole.FACILITY_OPERATOR.value:
        q = q.where(EmergencyCall.facility_id == user.facility_id)
    elif user.role == UserRole.TV.value:
        raise HTTPException(403, "TV roli faqat TV endpointdan foydalanadi")
    if status:
        q = q.where(EmergencyCall.status == status)
    return db.scalars(q).unique().all()


# -------------------- CALLS --------------------
@app.get("/api/v1/calls", response_model=list[CallOut])
def list_calls(
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return filtered_calls_for_user(db, user, status)


@app.get("/api/v1/calls/{call_id}", response_model=CallOut)
def get_call(
    call_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = load_call(db, call_id)
    if not call:
        raise HTTPException(404, "Chaqiruv topilmadi")
    ensure_call_access(user, call)
    return call


@app.post("/api/v1/calls", response_model=CallOut)
async def create_call(
    payload: CallCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value)),
):
    now = now_utc()
    call_no = f"{now:%Y%m%d}-{secrets.randbelow(90000) + 10000}"
    while db.scalar(select(EmergencyCall).where(EmergencyCall.call_no == call_no)):
        call_no = f"{now:%Y%m%d}-{secrets.randbelow(90000) + 10000}"

    call = EmergencyCall(
        call_no=call_no,
        patient_name=payload.patient_name.strip(), patient_age=payload.patient_age,
        patient_sex=payload.patient_sex, phone=payload.phone,
        address=payload.address.strip(), district=payload.district,
        call_lat=payload.call_lat, call_lon=payload.call_lon,
        complaint=payload.complaint, priority=payload.priority,
        status=CallStatus.NEW.value, created_by_id=user.id,
    )
    db.add(call); db.flush()
    add_event(db, call.id, CallStatus.NEW.value, user.id, "Chaqiruv yaratildi")
    audit(db, user.id, "CREATE_CALL", "call", call.id, call.call_no)
    db.commit()
    call = load_call(db, call.id)
    await manager.broadcast({"type": "call_created", "call_id": call.id, "status": call.status})
    return call


@app.post("/api/v1/calls/{call_id}/assign", response_model=CallOut)
async def assign_brigade(
    call_id: int, payload: AssignBrigade,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value)),
):
    call = load_call(db, call_id)
    if not call:
        raise HTTPException(404, "Chaqiruv topilmadi")
    if call.status != CallStatus.NEW.value:
        raise HTTPException(409, "Faqat yangi chaqiruvga brigada biriktiriladi")
    brigade = db.get(Brigade, payload.brigade_id)
    if not brigade or not brigade.active:
        raise HTTPException(404, "Brigada topilmadi")
    if brigade.status != BrigadeStatus.AVAILABLE.value:
        raise HTTPException(409, "Brigada bo‘sh emas")
    call.brigade_id = brigade.id
    call.status = CallStatus.ASSIGNED.value
    brigade.status = BrigadeStatus.BUSY.value
    add_event(db, call.id, CallStatus.ASSIGNED.value, user.id, f"Brigada {brigade.code} biriktirildi")
    audit(db, user.id, "ASSIGN_BRIGADE", "call", call.id, f"brigade={brigade.id}")
    db.commit()
    call = load_call(db, call.id)
    await manager.broadcast({"type": "call_updated", "call_id": call.id, "status": call.status})
    return call


@app.post("/api/v1/calls/{call_id}/status", response_model=CallOut)
async def change_status(
    call_id: int, payload: StatusChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = load_call(db, call_id)
    if not call:
        raise HTTPException(404, "Chaqiruv topilmadi")
    ensure_call_access(user, call, write=True)

    if user.role not in {UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.BRIGADE.value, UserRole.FACILITY_OPERATOR.value}:
        raise HTTPException(403, "Status o‘zgartirishga ruxsat yo‘q")

    target = payload.status.value
    if target not in TRANSITIONS.get(call.status, set()):
        raise HTTPException(409, f"{call.status} → {target} o‘tishi mumkin emas")

    if target == CallStatus.TO_FACILITY.value:
        if not payload.facility_id:
            raise HTTPException(422, "DPM tanlanishi shart")
        facility = db.get(Facility, payload.facility_id)
        if not facility or not facility.active:
            raise HTTPException(404, "DPM topilmadi")
        call.facility_id = facility.id

    if target == CallStatus.HANDED_OVER.value and user.role == UserRole.FACILITY_OPERATOR.value:
        if user.facility_id != call.facility_id:
            raise HTTPException(403, "Bemor boshqa DPMga biriktirilgan")

    call.status = target
    if target in {CallStatus.COMPLETED.value, CallStatus.CANCELLED.value}:
        call.completed_at = now_utc()
        if call.brigade_id:
            brigade = db.get(Brigade, call.brigade_id)
            if brigade:
                brigade.status = BrigadeStatus.AVAILABLE.value

    add_event(db, call.id, target, user.id, payload.note)
    audit(db, user.id, "CHANGE_STATUS", "call", call.id, target)
    db.commit()
    call = load_call(db, call.id)
    await manager.broadcast({"type": "call_updated", "call_id": call.id, "status": call.status})
    return call


@app.get("/api/v1/calls/{call_id}/events", response_model=list[EventOut])
def call_events(
    call_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = load_call(db, call_id)
    if not call:
        raise HTTPException(404, "Chaqiruv topilmadi")
    ensure_call_access(user, call)
    return db.scalars(select(CallEvent).where(CallEvent.call_id == call_id).order_by(CallEvent.created_at)).all()


@app.put("/api/v1/calls/{call_id}/clinical", response_model=CallOut)
async def upsert_clinical(
    call_id: int, payload: ClinicalUpsert,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = load_call(db, call_id)
    if not call:
        raise HTTPException(404, "Chaqiruv topilmadi")
    ensure_call_access(user, call, write=True)
    if user.role not in {UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.BRIGADE.value}:
        raise HTTPException(403, "Klinik karta uchun ruxsat yo‘q")

    if payload.preliminary_diagnosis is not None:
        call.preliminary_diagnosis = payload.preliminary_diagnosis
    clinical = db.scalar(select(ClinicalData).where(ClinicalData.call_id == call.id))
    if not clinical:
        clinical = ClinicalData(call_id=call.id)
        db.add(clinical)
    for field in [
        "diagnosis_code", "systolic_bp", "diastolic_bp", "pulse", "spo2",
        "temperature", "respiratory_rate", "glucose", "consciousness",
        "treatment", "medications", "notes",
    ]:
        value = getattr(payload, field)
        if value is not None:
            setattr(clinical, field, value)
    audit(db, user.id, "UPDATE_CLINICAL", "call", call.id)
    db.commit()
    call = load_call(db, call.id)
    await manager.broadcast({"type": "clinical_updated", "call_id": call.id})
    return call


# -------------------- GPS --------------------
@app.post("/api/v1/brigades/{brigade_id}/location")
async def update_location(
    brigade_id: int, payload: GPSUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    brigade = db.get(Brigade, brigade_id)
    if not brigade:
        raise HTTPException(404, "Brigada topilmadi")
    if user.role == UserRole.BRIGADE.value and user.brigade_id != brigade_id:
        raise HTTPException(403, "Boshqa brigada lokatsiyasini yuborib bo‘lmaydi")
    if user.role not in {UserRole.BRIGADE.value, UserRole.SUPER_ADMIN.value}:
        raise HTTPException(403, "GPS yuborishga ruxsat yo‘q")
    if payload.call_id:
        call = db.get(EmergencyCall, payload.call_id)
        if not call or call.brigade_id != brigade_id:
            raise HTTPException(422, "call_id brigadaga mos emas")

    point = GPSPoint(
        brigade_id=brigade_id, call_id=payload.call_id, lat=payload.lat, lon=payload.lon,
        speed_kmh=payload.speed_kmh, heading=payload.heading, accuracy_m=payload.accuracy_m,
    )
    db.add(point)
    brigade.last_lat = payload.lat; brigade.last_lon = payload.lon
    brigade.last_speed_kmh = payload.speed_kmh; brigade.last_location_at = now_utc()
    db.commit()
    await manager.broadcast({
        "type": "brigade_location", "brigade_id": brigade_id,
        "lat": payload.lat, "lon": payload.lon, "speed_kmh": payload.speed_kmh,
    })
    return {"ok": True}


@app.get("/api/v1/brigades/{brigade_id}/track", response_model=list[GPSPointOut])
def get_track(
    brigade_id: int, call_id: Optional[int] = None, limit: int = Query(default=500, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.MANAGEMENT.value)),
):
    q = select(GPSPoint).where(GPSPoint.brigade_id == brigade_id)
    if call_id:
        q = q.where(GPSPoint.call_id == call_id)
    q = q.order_by(GPSPoint.created_at.desc()).limit(limit)
    return list(reversed(db.scalars(q).all()))


# -------------------- DASHBOARD / TV --------------------
def build_summary(db: Session) -> DashboardSummary:
    today = now_utc().date()
    calls = db.scalars(select(EmergencyCall)).all()
    today_calls = [c for c in calls if c.created_at.date() == today]
    brigades = db.scalars(select(Brigade).where(Brigade.active == True)).all()  # noqa: E712
    return DashboardSummary(
        total_today=len(today_calls),
        active=sum(c.status in ACTIVE_STATUSES for c in today_calls),
        new=sum(c.status == CallStatus.NEW.value for c in today_calls),
        en_route=sum(c.status == CallStatus.EN_ROUTE.value for c in today_calls),
        at_patient=sum(c.status in {CallStatus.ARRIVED.value, CallStatus.PATIENT_ACCEPTED.value} for c in today_calls),
        to_facility=sum(c.status == CallStatus.TO_FACILITY.value for c in today_calls),
        completed=sum(c.status == CallStatus.COMPLETED.value for c in today_calls),
        cancelled=sum(c.status == CallStatus.CANCELLED.value for c in today_calls),
        available_brigades=sum(b.status == BrigadeStatus.AVAILABLE.value for b in brigades),
        busy_brigades=sum(b.status == BrigadeStatus.BUSY.value for b in brigades),
    )


@app.get("/api/v1/dashboard", response_model=DashboardSummary)
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.MANAGEMENT.value, UserRole.FACILITY_OPERATOR.value)),
):
    return build_summary(db)


@app.get("/api/v1/tv", response_model=TVDashboard)
def tv_dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.MANAGEMENT.value, UserRole.TV.value)),
):
    calls = db.scalars(call_query().where(EmergencyCall.status.in_(ACTIVE_STATUSES)).order_by(EmergencyCall.created_at.desc())).unique().all()
    tv_calls = [
        TVCallOut(
            call_no=c.call_no,
            district=c.district,
            diagnosis=c.preliminary_diagnosis or c.complaint,
            status=c.status,
            priority=c.priority,
            brigade_code=c.brigade.code if c.brigade else None,
            facility_name=(c.facility.short_name or c.facility.name) if c.facility else None,
            created_at=c.created_at,
        ) for c in calls
    ]
    brigades = db.scalars(select(Brigade).where(Brigade.active == True).order_by(Brigade.code)).all()  # noqa: E712
    return TVDashboard(summary=build_summary(db), calls=tv_calls, brigades=brigades)


# -------------------- ANALYTICS --------------------
def minutes_between(a: datetime, b: datetime) -> float:
    return max(0.0, (b - a).total_seconds() / 60.0)


@app.get("/api/v1/analytics", response_model=AnalyticsOut)
def analytics(
    days: int = Query(default=7, ge=1, le=365),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.MANAGEMENT.value)),
):
    since = now_utc() - timedelta(days=days)
    calls = db.scalars(select(EmergencyCall).where(EmergencyCall.created_at >= since)).all()
    call_ids = [c.id for c in calls]
    events = db.scalars(select(CallEvent).where(CallEvent.call_id.in_(call_ids)).order_by(CallEvent.created_at)).all() if call_ids else []
    by_call = defaultdict(list)
    for e in events:
        by_call[e.call_id].append(e)

    assign_mins, depart_mins, arrival_mins, handover_mins = [], [], [], []
    for c in calls:
        status_times = {}
        for e in by_call[c.id]:
            status_times.setdefault(e.status, e.created_at)
        if CallStatus.ASSIGNED.value in status_times:
            assign_mins.append(minutes_between(c.created_at, status_times[CallStatus.ASSIGNED.value]))
        if CallStatus.EN_ROUTE.value in status_times:
            depart_mins.append(minutes_between(c.created_at, status_times[CallStatus.EN_ROUTE.value]))
        if CallStatus.ARRIVED.value in status_times:
            arrival_mins.append(minutes_between(c.created_at, status_times[CallStatus.ARRIVED.value]))
        if CallStatus.HANDED_OVER.value in status_times:
            handover_mins.append(minutes_between(c.created_at, status_times[CallStatus.HANDED_OVER.value]))

    by_status = dict(Counter(c.status for c in calls))
    by_facility = Counter()
    facilities = {f.id: (f.short_name or f.name) for f in db.scalars(select(Facility)).all()}
    for c in calls:
        if c.facility_id:
            by_facility[facilities.get(c.facility_id, str(c.facility_id))] += 1

    completed = sum(c.status == CallStatus.COMPLETED.value for c in calls)
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    return AnalyticsOut(
        days=days, calls_total=len(calls), completed=completed,
        completion_rate=round((completed / len(calls) * 100), 1) if calls else 0.0,
        avg_assign_minutes=avg(assign_mins), avg_departure_minutes=avg(depart_mins),
        avg_arrival_minutes=avg(arrival_mins), avg_handover_minutes=avg(handover_mins),
        by_status=by_status, by_facility=dict(by_facility),
    )


@app.get("/api/v1/audit", response_model=list[AuditOut])
def audit_logs(
    limit: int = Query(default=200, ge=1, le=2000),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.MANAGEMENT.value)),
):
    return db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)).all()


@app.get("/api/v1/reports/calls.csv")
def calls_csv(
    days: int = Query(default=30, ge=1, le=3650),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.DISPATCHER.value, UserRole.MANAGEMENT.value)),
):
    since = now_utc() - timedelta(days=days)
    calls = db.scalars(call_query().where(EmergencyCall.created_at >= since).order_by(EmergencyCall.created_at.desc())).unique().all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["call_no", "created_at", "patient_name", "age", "district", "address", "complaint", "diagnosis", "priority", "status", "brigade", "facility", "completed_at"])
    for c in calls:
        writer.writerow([
            c.call_no, c.created_at.isoformat(), c.patient_name, c.patient_age or "", c.district or "", c.address,
            c.complaint or "", c.preliminary_diagnosis or "", c.priority, c.status,
            c.brigade.code if c.brigade else "", (c.facility.short_name or c.facility.name) if c.facility else "",
            c.completed_at.isoformat() if c.completed_at else "",
        ])
    data = "\ufeff" + buf.getvalue()
    headers = {"Content-Disposition": f'attachment; filename="103_calls_{days}d.csv"'}
    return StreamingResponse(iter([data]), media_type="text/csv; charset=utf-8", headers=headers)


# -------------------- WEBSOCKET --------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if not user or not user.active:
                await websocket.close(code=4401)
                return
    except Exception:
        await websocket.close(code=4401)
        return

    await manager.connect(websocket)
    try:
        await websocket.send_json({"type": "connected"})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
