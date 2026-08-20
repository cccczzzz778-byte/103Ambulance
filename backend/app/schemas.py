from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from .models import CallStatus, UserRole


class LoginRequest(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str
    brigade_id: Optional[int] = None
    facility_id: Optional[int] = None
    active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=200)
    role: UserRole
    brigade_id: Optional[int] = None
    facility_id: Optional[int] = None


class UserPasswordReset(BaseModel):
    password: str = Field(min_length=8, max_length=200)


class FacilityCreate(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    short_name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None


class FacilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    short_name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    active: bool


class BrigadeCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    vehicle_plate: Optional[str] = None
    station_name: Optional[str] = None


class BrigadeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    vehicle_plate: Optional[str] = None
    station_name: Optional[str] = None
    status: str
    last_lat: Optional[float] = None
    last_lon: Optional[float] = None
    last_speed_kmh: Optional[float] = None
    last_location_at: Optional[datetime] = None
    active: bool


class CallCreate(BaseModel):
    patient_name: str = Field(min_length=2, max_length=255)
    patient_age: Optional[int] = Field(default=None, ge=0, le=130)
    patient_sex: Optional[str] = Field(default=None, max_length=16)
    phone: Optional[str] = None
    address: str = Field(min_length=3, max_length=500)
    district: Optional[str] = None
    call_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    call_lon: Optional[float] = Field(default=None, ge=-180, le=180)
    complaint: Optional[str] = None
    priority: int = Field(default=3, ge=1, le=5)


class AssignBrigade(BaseModel):
    brigade_id: int


class StatusChange(BaseModel):
    status: CallStatus
    note: Optional[str] = None
    facility_id: Optional[int] = None


class ClinicalUpsert(BaseModel):
    preliminary_diagnosis: Optional[str] = None
    diagnosis_code: Optional[str] = None
    systolic_bp: Optional[int] = Field(default=None, ge=20, le=300)
    diastolic_bp: Optional[int] = Field(default=None, ge=10, le=200)
    pulse: Optional[int] = Field(default=None, ge=0, le=300)
    spo2: Optional[int] = Field(default=None, ge=0, le=100)
    temperature: Optional[float] = Field(default=None, ge=20, le=45)
    respiratory_rate: Optional[int] = Field(default=None, ge=0, le=100)
    glucose: Optional[float] = Field(default=None, ge=0, le=100)
    consciousness: Optional[str] = None
    treatment: Optional[str] = None
    medications: Optional[str] = None
    notes: Optional[str] = None


class ClinicalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    diagnosis_code: Optional[str] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    pulse: Optional[int] = None
    spo2: Optional[int] = None
    temperature: Optional[float] = None
    respiratory_rate: Optional[int] = None
    glucose: Optional[float] = None
    consciousness: Optional[str] = None
    treatment: Optional[str] = None
    medications: Optional[str] = None
    notes: Optional[str] = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    note: Optional[str] = None
    actor_user_id: Optional[int] = None
    created_at: datetime


class CallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    call_no: str
    patient_name: str
    patient_age: Optional[int] = None
    patient_sex: Optional[str] = None
    phone: Optional[str] = None
    address: str
    district: Optional[str] = None
    call_lat: Optional[float] = None
    call_lon: Optional[float] = None
    complaint: Optional[str] = None
    preliminary_diagnosis: Optional[str] = None
    priority: int
    status: str
    brigade_id: Optional[int] = None
    facility_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    brigade: Optional[BrigadeOut] = None
    facility: Optional[FacilityOut] = None
    clinical: Optional[ClinicalOut] = None


class GPSUpdate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    speed_kmh: Optional[float] = Field(default=None, ge=0, le=300)
    heading: Optional[float] = Field(default=None, ge=0, le=360)
    accuracy_m: Optional[float] = Field(default=None, ge=0, le=5000)
    call_id: Optional[int] = None


class GPSPointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    lat: float
    lon: float
    speed_kmh: Optional[float] = None
    heading: Optional[float] = None
    accuracy_m: Optional[float] = None
    created_at: datetime


class DashboardSummary(BaseModel):
    total_today: int
    active: int
    new: int
    en_route: int
    at_patient: int
    to_facility: int
    completed: int
    cancelled: int
    available_brigades: int
    busy_brigades: int


class TVCallOut(BaseModel):
    call_no: str
    district: Optional[str] = None
    diagnosis: Optional[str] = None
    status: str
    priority: int
    brigade_code: Optional[str] = None
    facility_name: Optional[str] = None
    created_at: datetime


class TVDashboard(BaseModel):
    summary: DashboardSummary
    calls: list[TVCallOut]
    brigades: list[BrigadeOut]


class AnalyticsOut(BaseModel):
    days: int
    calls_total: int
    completed: int
    completion_rate: float
    avg_assign_minutes: Optional[float] = None
    avg_departure_minutes: Optional[float] = None
    avg_arrival_minutes: Optional[float] = None
    avg_handover_minutes: Optional[float] = None
    by_status: dict[str, int]
    by_facility: dict[str, int]


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: Optional[int] = None
    action: str
    entity_type: str
    entity_id: Optional[int] = None
    detail: Optional[str] = None
    created_at: datetime
