from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    first_name: str
    last_name: str
    birth_date: str | None = None
    sex: str | None = None
    height_cm: float | None = None
    notes: str | None = None


class ProfileUpdate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    birth_date: str | None = None
    sex: str | None = None
    height_cm: float | None = Field(default=None, ge=50, le=250)
    notes: str | None = Field(default=None, max_length=2000)


class VitalIn(BaseModel):
    measured_at: datetime
    weight_kg: float | None = Field(default=None, ge=20, le=400)
    systolic: int | None = Field(default=None, ge=50, le=300)
    diastolic: int | None = Field(default=None, ge=30, le=200)
    pulse: int | None = Field(default=None, ge=20, le=250)
    spo2: int | None = Field(default=None, ge=50, le=100)
    temperature: float | None = Field(default=None, ge=30, le=45)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode='after')
    def at_least_one(self):
        if all(getattr(self, k) is None for k in ['weight_kg', 'systolic', 'diastolic', 'pulse', 'spo2', 'temperature']):
            raise ValueError('At least one measurement is required')
        return self


class VitalOut(VitalIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class IndicatorIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    category: str = 'Загальні'
    unit: str = ''
    ref_min: float | None = None
    ref_max: float | None = None
    aliases: list[str] = Field(default_factory=list)
    marked_low: float | None = None
    marked_high: float | None = None
    active: bool = True

    @model_validator(mode='after')
    def ranges_are_ordered(self):
        if self.ref_min is not None and self.ref_max is not None and self.ref_min > self.ref_max:
            raise ValueError('ref_min must not exceed ref_max')
        return self


class IndicatorOut(IndicatorIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class LabResultIn(BaseModel):
    indicator_id: int
    value: float
    unit_override: str | None = None
    ref_min_override: float | None = None
    ref_max_override: float | None = None
    note: str | None = None


class LabTestIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    lab_name: str | None = None
    collected_at: datetime
    results: list[LabResultIn] = Field(min_length=1)


class DocumentLabResultIn(BaseModel):
    indicator_id: int | None = None
    raw_name: str | None = Field(default=None, max_length=255)
    raw_code: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default='Автоматично розпізнані', max_length=120)
    value: float
    unit_override: str | None = Field(default=None, max_length=50)
    ref_min_override: float | None = None
    ref_max_override: float | None = None
    note: str | None = None

    @model_validator(mode='after')
    def known_or_named(self):
        if self.indicator_id is None and not (self.raw_name and self.raw_name.strip()):
            raise ValueError('raw_name is required when indicator_id is missing')
        return self


class DocumentImportIn(BaseModel):
    report_title: str = Field(min_length=1, max_length=255)
    lab_name: str | None = Field(default=None, max_length=255)
    collected_at: datetime
    lab_results: list[DocumentLabResultIn] = Field(default_factory=list)
    vital: VitalIn | None = None

    @model_validator(mode='after')
    def has_something_to_import(self):
        if not self.lab_results and self.vital is None:
            raise ValueError('At least one laboratory result or vital measurement is required')
        return self
