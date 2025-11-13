import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_session
from ..kafka import kafka_publisher
from ..models import CatalogUser, DatabaseInstance, Schedule, Server
from ..config import get_settings


settings = get_settings()

router = APIRouter(prefix="/schedules", tags=["schedules"])


def _resolve_topic(action: str) -> str:
    normalized = action.lower()
    if normalized == "backup":
        return settings.kafka_backup_topic
    if normalized == "restore":
        return settings.kafka_restore_topic
    raise ValueError(f"Unsupported action: {action}")


@router.post("", response_model=schemas.ScheduleRead, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    payload: schemas.ScheduleCreate,
    session: AsyncSession = Depends(get_session)
) -> schemas.ScheduleRead:
    server = await session.get(Server, payload.server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Server not found")
    database = await session.get(DatabaseInstance, payload.database_id)
    if not database:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Database not found")
    if payload.owner_id:
        owner = await session.get(CatalogUser, payload.owner_id)
        if not owner:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Owner not found")

    schedule = Schedule(**payload.model_dump())
    session.add(schedule)
    await session.commit()
    await session.refresh(schedule)

    topic = _resolve_topic(payload.action)
    event = {
        "schedule_id": str(schedule.id),
        "action": payload.action,
        "server_id": str(payload.server_id),
        "database_id": str(payload.database_id),
        "owner_id": str(payload.owner_id) if payload.owner_id else None,
        "cron_expression": payload.cron_expression,
    }
    await kafka_publisher.send(topic, event)

    return schemas.ScheduleRead.model_validate(schedule)


@router.get("", response_model=list[schemas.ScheduleRead])
async def list_schedules(session: AsyncSession = Depends(get_session)) -> list[schemas.ScheduleRead]:
    result = await session.execute(select(Schedule))
    schedules = result.scalars().all()
    return [schemas.ScheduleRead.model_validate(schedule) for schedule in schedules]


@router.get("/{schedule_id}", response_model=schemas.ScheduleRead)
async def get_schedule(schedule_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.ScheduleRead:
    schedule = await session.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    return schemas.ScheduleRead.model_validate(schedule)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(schedule_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> None:
    schedule = await session.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    await session.delete(schedule)
    await session.commit()
