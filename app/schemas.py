from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


class ProjectBase(BaseModel):
    name: str
    desc: Optional[str] = None
    start_date: Optional[date] = None


class PlaceBase(BaseModel):
    external_id: str
    notes: Optional[str] = None
    is_visited: bool = False


class PlaceCreate(PlaceBase):
    pass


class ProjectCreate(ProjectBase):
    places: List[PlaceCreate] = Field(default_factory=list)


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    desc: Optional[str] = None
    start_date: Optional[date] = None


class ProjectOut(ProjectBase):
    id: int
    is_completed: bool

    class Config:
        from_attributes = True


class PlaceUpdate(BaseModel):
    notes: Optional[str] = None
    is_visited: Optional[bool] = None


class PlaceOut(PlaceBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True
