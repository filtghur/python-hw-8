from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr

class UserProfileBase(BaseModel):
    full_name: str
    age: int

class UserProfileCreate(UserProfileBase):
    pass

class UserProfileOut(UserProfileBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ProgramBase(BaseModel):
    title: str
    weeks: int

class ProgramCreate(ProgramBase):
    user_id: int

class ProgramUpdate(BaseModel):
    title: Optional[str] = None
    weeks: Optional[int] = None
    archived: Optional[bool] = None

class ProgramOut(ProgramBase):
    id: int
    archived: bool
    owner_id: int
    model_config = ConfigDict(from_attributes=True)

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    profile: Optional[UserProfileCreate] = None

class UserOut(UserBase):
    id: int
    archived: bool
    profile: Optional[UserProfileOut] = None
    programs: List[ProgramOut] = []
    model_config = ConfigDict(from_attributes=True)

class UserProgramsCount(BaseModel):
    user_id: int
    email: EmailStr
    programs_count: int

class UserAvgWeeks(BaseModel):
    user_id: int
    email: EmailStr
    avg_weeks: float
