from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from server.config.database import get_db
from server.schemas.project import ProjectCreate, ProjectResponse, ProjectResize, ProjectRename
from server.schemas.member import MemberResponse, AddMemberRequest, UpdateRoleRequest
from server.db.models.user import User
from server.db.models.project import Project
from server.db.models.project_member import ProjectMember
from server.api.v1.dependencies import get_current_user, require_project_role

router = APIRouter()


def _attach_role(project: Project, role: str) -> Project:
    """Возвращает проект с заполненным my_role (owner -> admin)."""
    project.my_role = "admin" if role == "owner" else role
    return project


@router.post("/create_project", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = Project(
        name=project_in.name,
        description=project_in.description,
        owner_id=current_user.id,
        width=project_in.width,
        length=project_in.length,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return _attach_role(project, "owner")


@router.get("/user_projects", response_model=list[ProjectResponse])
async def get_user_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Проекты, где пользователь владелец ИЛИ участник
    result = await db.execute(
        select(Project).where(
            or_(
                Project.owner_id == current_user.id,
                Project.id.in_(
                    select(ProjectMember.project_id).where(ProjectMember.user_id == current_user.id)
                )
            )
        )
    )
    projects = result.scalars().all()

    # Подтянем роли: сначала помечаем все свои как owner
    owned_ids = {p.id for p in projects if p.owner_id == current_user.id}
    if owned_ids:
        owned = {p.id: p for p in projects if p.id in owned_ids}
        for p in owned.values():
            p.my_role = "admin"

    # Потом роли участника для остальных
    member_ids = [p.id for p in projects if p.id not in owned_ids]
    if member_ids:
        result = await db.execute(
            select(ProjectMember).where(
                ProjectMember.user_id == current_user.id,
                ProjectMember.project_id.in_(member_ids),
            )
        )
        roles = {m.project_id: m.role for m in result.scalars().all()}
        for p in projects:
            if p.id not in owned_ids:
                p.my_role = roles.get(p.id)
    return projects


@router.get("/project/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    role: str = Depends(require_project_role("owner", "admin", "engineer", "viewer")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _attach_role(project, role)


@router.put("/rename_project/{project_id}", response_model=ProjectResponse)
async def rename_project(
    project_id: int,
    new_data: ProjectRename,
    role: str = Depends(require_project_role("owner")),  # только владелец
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.name = new_data.name
    project.description = new_data.description
    await db.commit()
    await db.refresh(project)
    return _attach_role(project, role)


@router.put("/resize_project", response_model=ProjectResponse)
async def resize_project(
    new_size: ProjectResize,
    role: str = Depends(require_project_role("owner", "admin", "engineer")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == new_size.id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.length = new_size.length
    project.width = new_size.width
    await db.commit()
    await db.refresh(project)
    return _attach_role(project, role)


@router.delete("/delete_project/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Удалять проект может только владелец
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")
    await db.delete(project)
    await db.commit()


# ===== Участники =====

@router.get("/project/{project_id}/members", response_model=list[MemberResponse])
async def list_members(
    project_id: int,
    role: str = Depends(require_project_role("owner", "admin", "engineer", "viewer")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    items = []
    # Владелец — всегда admin
    owner_user = project.user if project.user else (
        (await db.execute(select(User).where(User.id == project.owner_id))).scalar_one()
    )
    items.append(MemberResponse(
        user_id=owner_user.id, username=owner_user.username, email=owner_user.email,
        role="admin", is_owner=True,
    ))

    result = await db.execute(
        select(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .where(ProjectMember.project_id == project_id)
    )
    for m, u in result.all():
        items.append(MemberResponse(
            user_id=u.id, username=u.username, email=u.email,
            role=m.role, is_owner=False,
        ))
    return items


@router.post("/project/{project_id}/members", status_code=status.HTTP_201_CREATED)
async def add_member(
    project_id: int,
    body: AddMemberRequest,
    role: str = Depends(require_project_role("owner")),  # только владелец
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_user = await User.get_user_by_username(db, body.username)
    if not new_user:
        raise HTTPException(status_code=404, detail="User not found")
    if new_user.id == project.owner_id:
        raise HTTPException(status_code=400, detail="Cannot add project owner as member")

    existing = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == new_user.id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="User already in project")

    db.add(ProjectMember(user_id=new_user.id, project_id=project.id, role=body.role))
    await db.commit()
    return {"status": "ok"}


@router.put("/project/{project_id}/members/{user_id}", response_model=MemberResponse)
async def update_member_role(
    project_id: int,
    user_id: int,
    body: UpdateRoleRequest,
    role: str = Depends(require_project_role("owner")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user_id == project.owner_id:
        raise HTTPException(status_code=400, detail="Cannot change owner's role")

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.role = body.role
    await db.commit()

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one()
    return MemberResponse(
        user_id=user.id, username=user.username, email=user.email,
        role=member.role, is_owner=False,
    )


@router.delete("/project/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    project_id: int,
    user_id: int,
    role: str = Depends(require_project_role("owner")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user_id == project.owner_id:
        raise HTTPException(status_code=400, detail="Cannot remove project owner")

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    await db.delete(member)
    await db.commit()