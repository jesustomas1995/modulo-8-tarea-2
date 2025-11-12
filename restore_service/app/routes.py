import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import schemas
from .database import get_session
from .kafka import worker
from .models import RestoreJob


router = APIRouter(prefix="/restores", tags=["restores"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def request_restore(payload: schemas.RestoreRequest) -> dict:
    event = {
        "server_id": str(payload.server_id),
        "database_id": str(payload.database_id),
        "schedule_id": str(payload.schedule_id) if payload.schedule_id else None,
        "metadata": payload.metadata or {},
    }
    await worker.publish_restore_request(event)
    return {"message": "Restore request accepted", "event": event}


@router.get("", response_model=list[schemas.RestoreJobRead])
async def list_restores(session: AsyncSession = Depends(get_session)) -> list[schemas.RestoreJobRead]:
    result = await session.execute(select(RestoreJob).order_by(RestoreJob.created_at.desc()))
    jobs = result.scalars().all()
    return [schemas.RestoreJobRead.model_validate(job) for job in jobs]


@router.get("/{job_id}", response_model=schemas.RestoreJobRead)
async def get_restore(job_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.RestoreJobRead:
    job = await session.get(RestoreJob, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restore job not found")
    return schemas.RestoreJobRead.model_validate(job)
