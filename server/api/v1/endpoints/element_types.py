from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from server.config.database import get_db
from server.db.models.element import Element
from server.db.models.user import User
from server.db.models.element_type import ElementType
from server.schemas.element_type import ElementTypeResponse, ElementTypeCreate
from server.api.v1.dependencies import get_current_user, require_project_role

router = APIRouter()


@router.get("/element_type/{element_id}", response_model=ElementTypeResponse)
async def get_element_type(
    element_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Element).where(Element.id == element_id))
    element = result.scalar_one_or_none()
    if not element:
        raise HTTPException(status_code=404, detail="Элемент не найден")

    # Проверка доступа к проекту (любая роль — чтение разрешено всем участникам)
    _ = require_project_role("owner", "admin", "engineer", "viewer")
    # Фактически запускаем зависимость через Depends не получится внутри функции,
    # поэтому повторяем логику проверки доступа:
    from server.db.models.project import Project
    from server.db.models.project_member import ProjectMember
    result = await db.execute(select(Project).where(Project.id == element.project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.owner_id != current_user.id:
        result = await db.execute(select(ProjectMember).where(
            ProjectMember.user_id == current_user.id,
            ProjectMember.project_id == project.id
        ))
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Access denied")

    result = await db.execute(select(ElementType).where(ElementType.id == element.element_type_id))
    et = result.scalar_one_or_none()
    if not et:
        raise HTTPException(status_code=404, detail="Тип элемента не найден")
    return et


@router.post("/upload_element_type", response_model=ElementTypeResponse)
async def upload(
    type_in: ElementTypeCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    new_type = ElementType(
        title=type_in.title,
        length=type_in.length,
        width=type_in.width,
        height=type_in.height,
        zone_length=type_in.zone_length,
        zone_width=type_in.zone_width,
        description=type_in.description,
    )
    db.add(new_type)
    await db.commit()
    await db.refresh(new_type)
    return new_type


@router.get("/all_element_types", response_model=list[ElementTypeResponse])
async def get_element_types(
    db: AsyncSession = Depends(get_db),
):
    return (await db.execute(select(ElementType))).scalars().all()
