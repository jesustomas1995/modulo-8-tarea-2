import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_session
from ..models import CatalogUser


router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=schemas.CatalogUserRead, status_code=status.HTTP_201_CREATED)
async def create_user(payload: schemas.CatalogUserCreate, session: AsyncSession = Depends(get_session)) -> schemas.CatalogUserRead:
    user = CatalogUser(**payload.model_dump())
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return schemas.CatalogUserRead.model_validate(user)


@router.get("", response_model=list[schemas.CatalogUserRead])
async def list_users(session: AsyncSession = Depends(get_session)) -> list[schemas.CatalogUserRead]:
    result = await session.execute(select(CatalogUser))
    users = result.scalars().all()
    return [schemas.CatalogUserRead.model_validate(user) for user in users]


@router.get("/{user_id}", response_model=schemas.CatalogUserRead)
async def get_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.CatalogUserRead:
    user = await session.get(CatalogUser, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return schemas.CatalogUserRead.model_validate(user)


@router.put("/{user_id}", response_model=schemas.CatalogUserRead)
async def update_user(
    user_id: uuid.UUID, payload: schemas.CatalogUserCreate, session: AsyncSession = Depends(get_session)
) -> schemas.CatalogUserRead:
    user = await session.get(CatalogUser, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    for key, value in payload.model_dump().items():
        setattr(user, key, value)
    await session.commit()
    await session.refresh(user)
    return schemas.CatalogUserRead.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> None:
    user = await session.get(CatalogUser, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await session.delete(user)
    await session.commit()
