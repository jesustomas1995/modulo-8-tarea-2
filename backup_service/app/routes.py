import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import schemas
from .database import get_session
from .kafka import worker
from .models import BackupJob


router = APIRouter(prefix="/backups", tags=["backups"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def request_backup(payload: schemas.BackupRequest) -> dict:
    event = {
        "server_id": str(payload.server_id),
        "database_id": str(payload.database_id),
        "schedule_id": str(payload.schedule_id) if payload.schedule_id else None,
        "metadata": payload.metadata or {},
    }
    await worker.publish_backup_request(event)
    return {"message": "Backup request accepted", "event": event}


@router.get("", response_model=list[schemas.BackupJobRead])
async def list_backups(session: AsyncSession = Depends(get_session)) -> list[schemas.BackupJobRead]:
    result = await session.execute(select(BackupJob).order_by(BackupJob.created_at.desc()))
    jobs = result.scalars().all()
    return [schemas.BackupJobRead.model_validate(job) for job in jobs]


@router.get("/{job_id}", response_model=schemas.BackupJobRead)
async def get_backup(job_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.BackupJobRead:
    job = await session.get(BackupJob, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup job not found")
    return schemas.BackupJobRead.model_validate(job)
