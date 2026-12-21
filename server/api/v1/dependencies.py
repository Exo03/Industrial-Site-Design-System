from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt, JWTError

from server.config.database import get_db
from server.config.settings import settings
from server.db.models.user import User
from server.db.models.project import Project
from server.db.models.project_member import ProjectMember

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/token")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError, TypeError):
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise credentials_exception
    return user


async def get_project_role(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> str:
    """Возвращает роль пользователя в проекте: 'owner' для владельца или значение role из project_members."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.owner_id == current_user.id:
        return "owner"

    result = await db.execute(select(ProjectMember).where(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == current_user.id,
    ))
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=403, detail="Access denied")
    return member.role


def require_project_role(*allowed: str):
    """Фабрика зависимостей для проверки роли.
    allowed: 'owner', 'admin', 'engineer', 'viewer'.
    'owner' означает «только владелец проекта».
    """
    allowed_set = set(allowed)

    async def dependency(
        role: str = Depends(get_project_role),
    ):
        if "owner" in allowed_set and role == "owner":
            return role
        if role in allowed_set:
            return role
        raise HTTPException(status_code=403, detail="Access denied")

    return dependency
