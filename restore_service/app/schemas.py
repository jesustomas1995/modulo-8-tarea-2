import datetime as dt
import uuid

from pydantic import BaseModel, Field


class RestoreRequest(BaseModel):
    server_id: uuid.UUID
    database_id: uuid.UUID
    schedule_id: uuid.UUID | None = None
    metadata: dict | None = Field(default=None)


class RestoreJobRead(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID | None = None
    server_id: uuid.UUID
    database_id: uuid.UUID
    status: str
    log: str | None = None
    created_at: dt.datetime
    updated_at: dt.datetime

    class Config:
        from_attributes = True
