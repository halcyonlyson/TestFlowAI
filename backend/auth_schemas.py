from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool, model_validator

Role = Literal["ADMIN", "QA_LEAD", "TESTER"]
Username = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{2,63}$")]
Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)


class NewUser(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username
    password: Password
    role: Role

    @model_validator(mode="after")
    def valid_password(self):
        if not self.password.get_secret_value().strip():
            raise ValueError("Password cannot be blank")
        return self


class UserChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role | None = None
    is_active: StrictBool | None = None
    password: Password | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError("Provide at least one non-null account field")
        if self.password and not self.password.get_secret_value().strip():
            raise ValueError("Password cannot be blank")
        return self


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: Role
    is_active: bool


class CsrfView(BaseModel):
    csrf_token: str


class SessionView(CsrfView):
    user: UserView
    expires_at: int
