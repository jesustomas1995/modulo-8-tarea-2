import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_session
from ..models import Server


router = APIRouter(prefix="/servers", tags=["servers"])


@router.post("", response_model=schemas.ServerRead, status_code=status.HTTP_201_CREATED)
async def create_server(payload: schemas.ServerCreate, session: AsyncSession = Depends(get_session)) -> schemas.ServerRead:
    server = Server(**payload.model_dump())
    session.add(server)
    await session.commit()
    await session.refresh(server)
    return schemas.ServerRead.model_validate(server)


@router.get("", response_model=list[schemas.ServerRead])
async def list_servers(session: AsyncSession = Depends(get_session)) -> list[schemas.ServerRead]:
    result = await session.execute(select(Server))
    servers = result.scalars().all()
    return [schemas.ServerRead.model_validate(server) for server in servers]


@router.get("/{server_id}", response_model=schemas.ServerRead)
async def get_server(server_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> schemas.ServerRead:
    server = await session.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    return schemas.ServerRead.model_validate(server)


@router.put("/{server_id}", response_model=schemas.ServerRead)
async def update_server(
    server_id: uuid.UUID, payload: schemas.ServerCreate, session: AsyncSession = Depends(get_session)
) -> schemas.ServerRead:
    server = await session.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    for key, value in payload.model_dump().items():
        setattr(server, key, value)
    await session.commit()
    await session.refresh(server)
    return schemas.ServerRead.model_validate(server)


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(server_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> None:
    server = await session.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")
    await session.delete(server)
    await session.commit()
