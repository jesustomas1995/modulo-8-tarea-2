import datetime as dt
import uuid

from pydantic import BaseModel, Field


class ServerBase(BaseModel):
    name: str
    host: str
    environment: str = Field(default="production")
    description: str | None = None


class ServerCreate(ServerBase):
    pass


class ServerRead(ServerBase):
    id: uuid.UUID

    class Config:
        from_attributes = True


class CatalogUserBase(BaseModel):
    username: str
    email: str
    role: str = "operator"


class CatalogUserCreate(CatalogUserBase):
    pass


class CatalogUserRead(CatalogUserBase):
    id: uuid.UUID
    created_at: dt.datetime

    class Config:
        from_attributes = True


class DatabaseBase(BaseModel):
    name: str
    engine: str
    version: str
    server_id: uuid.UUID


class DatabaseCreate(DatabaseBase):
    pass


class DatabaseRead(DatabaseBase):
    id: uuid.UUID

    class Config:
        from_attributes = True


class ScheduleBase(BaseModel):
    name: str
    cron_expression: str
    action: str
    server_id: uuid.UUID
    database_id: uuid.UUID
    owner_id: uuid.UUID | None = None


class ScheduleCreate(ScheduleBase):
    pass


class ScheduleRead(ScheduleBase):
    id: uuid.UUID
    created_at: dt.datetime

    class Config:
        from_attributes = True
