from pydantic import BaseModel, Field, field_validator


class CatBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    years_of_experience: int = Field(..., ge=0)
    breed: str = Field(..., min_length=1, max_length=100)
    salary: float = Field(..., gt=0)


class CatCreate(CatBase):
    pass


class CatUpdate(BaseModel):
    salary: float = Field(..., gt=0)


class CatResponse(CatBase):
    id: int

    class Config:
        from_attributes = True


class TargetBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    country: str = Field(..., min_length=1, max_length=100)
    notes: str = Field(default="", max_length=5000)


class TargetCreate(TargetBase):
    pass


class TargetUpdate(BaseModel):
    notes: str | None = Field(default=None, max_length=5000)
    complete: bool | None = None


class TargetResponse(TargetBase):
    id: int
    complete: bool

    class Config:
        from_attributes = True


class MissionBase(BaseModel):
    pass


class MissionCreate(MissionBase):
    targets: list[TargetCreate] = Field(..., min_length=1, max_length=3)

    @field_validator("targets")
    @classmethod
    def validate_targets_count(cls, v):
        if len(v) < 1 or len(v) > 3:
            raise ValueError("A mission must have between 1 and 3 targets")
        return v


class MissionResponse(MissionBase):
    id: int
    cat_id: int | None
    complete: bool
    targets: list[TargetResponse]

    class Config:
        from_attributes = True


class MissionWithCatResponse(MissionResponse):
    cat: CatResponse | None

    class Config:
        from_attributes = True


class AssignCatRequest(BaseModel):
    cat_id: int
