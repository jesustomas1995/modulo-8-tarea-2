import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_session
from ..models import DatabaseInstance, Server


router = APIRouter(prefix="/databases", tags=["databases"])


@router.post("", response_model=schemas.DatabaseRead, status_code=status.HTTP_201_CREATED)
async def create_database(
    payload: schemas.DatabaseCreate,
    session: AsyncSession = Depends(get_session)
) -> schemas.DatabaseRead:
    print(payload)
    server = await session.get(Server, payload.server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Server not found")
    database = DatabaseInstance(**payload.model_dump())
    session.add(database)
    await session.commit()
    await session.refresh(database)
    return schemas.DatabaseRead.model_validate(database)


@router.get("", response_model=list[schemas.DatabaseRead])
async def list_databases(session: AsyncSession = Depends(get_session)) -> list[schemas.DatabaseRead]:
    result = await session.execute(select(DatabaseInstance))
    databases = result.scalars().all()
    return [schemas.DatabaseRead.model_validate(database) for database in databases]


@router.get("/{database_id}", response_model=schemas.DatabaseRead)
async def get_database(database_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.DatabaseRead:
    database = await session.get(DatabaseInstance, database_id)
    if not database:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")
    return schemas.DatabaseRead.model_validate(database)


@router.put("/{database_id}", response_model=schemas.DatabaseRead)
async def update_database(
    database_id: uuid.UUID, payload: schemas.DatabaseCreate, session: AsyncSession = Depends(get_session)
) -> schemas.DatabaseRead:
    database = await session.get(DatabaseInstance, database_id)
    if not database:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")
    for key, value in payload.model_dump().items():
        setattr(database, key, value)
    await session.commit()
    await session.refresh(database)
    return schemas.DatabaseRead.model_validate(database)


@router.delete("/{database_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_database(database_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> None:
    database = await session.get(DatabaseInstance, database_id)
    if not database:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")
    await session.delete(database)
    await session.commit()
