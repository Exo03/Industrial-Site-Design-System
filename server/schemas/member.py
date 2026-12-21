from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["admin", "engineer", "viewer"]


class MemberResponse(BaseModel):
    user_id: int
    username: str
    email: str
    role: Role
    is_owner: bool

    class Config:
        from_attributes = True


class AddMemberRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    role: Role = "viewer"


class UpdateRoleRequest(BaseModel):
    role: Role
