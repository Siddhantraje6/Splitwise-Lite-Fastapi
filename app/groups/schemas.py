from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class GroupCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)


class GroupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_by: int
    created_at: datetime


class MemberRead(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    joined_at: datetime


class GroupDetail(GroupRead):
    members: list[MemberRead]


class MemberAdd(BaseModel):
    email: EmailStr