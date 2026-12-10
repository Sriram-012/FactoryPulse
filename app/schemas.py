from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MachineIn(BaseModel):
    code: str = Field(min_length=2, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=100)
    location: str = Field(default="", max_length=100)


class MachineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=100)


class ReadingIn(BaseModel):
    """Payload published by a machine over MQTT."""
    temperature: float = Field(ge=-50, le=500)
    vibration: float = Field(ge=0, le=100)
    pressure: float = Field(ge=0, le=100)


class ReadingOut(ReadingIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    created_at: datetime


class MachineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    location: str
    status: str
    created_at: datetime
    simulated: bool = True
    latest_reading: ReadingOut | None = None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    sensor: str
    severity: str
    message: str
    value: float
    acknowledged: bool
    resolved: bool
    created_at: datetime
