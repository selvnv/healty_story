import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmailPayload(BaseModel):
    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            raise ValueError("Укажи корректный email")
        return normalized


class Credentials(EmailPayload):
    password: str = Field(min_length=12, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    email_verified: bool
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserRead
    csrf_token: str


class RegistrationStatus(BaseModel):
    registration_available: bool


class PasswordConfirmation(BaseModel):
    # The current password must be checked on the server, not just the UI.
    current_password: str = Field(min_length=1, max_length=128)


class PasswordChange(PasswordConfirmation):
    new_password: str = Field(min_length=12, max_length=128)


class AccountDeletion(PasswordConfirmation):
    confirm: bool


class TokenPayload(BaseModel):
    # 32 random bytes encoded with token_urlsafe.
    token: str = Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")


class PasswordReset(TokenPayload):
    new_password: str = Field(min_length=12, max_length=128)


class RecoveryStatus(BaseModel):
    available: bool
