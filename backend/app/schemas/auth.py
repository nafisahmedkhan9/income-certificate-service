from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import Role


class LoginRequest(BaseModel):
    email: Annotated[
        str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=254)
    ] = Field(examples=["clerk@sevasetu.demo"])
    password: str = Field(min_length=1, max_length=128, examples=["Demo@12345"])


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    name_mr: str | None
    email: str
    role: Role
    is_active: bool
