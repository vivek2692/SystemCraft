import uuid
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

NormalizedEmail = Annotated[EmailStr, AfterValidator(lambda v: v.lower())]
DisplayName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]


class RegisterRequest(BaseModel):
    email: NormalizedEmail
    password: str = Field(min_length=3, max_length=128)
    display_name: DisplayName


class LoginRequest(BaseModel):
    email: NormalizedEmail
    password: str = Field(min_length=3, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
