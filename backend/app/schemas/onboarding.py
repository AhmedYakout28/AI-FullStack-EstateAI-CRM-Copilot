from datetime import datetime
from pydantic import BaseModel, Field

class InvitationCreate(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    role: str = Field(default='agent', pattern='^(admin|manager|agent)$')
    agent_id: int | None = None

class InvitationOut(BaseModel):
    id: int
    email: str
    role: str
    agent_id: int | None
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime

class AcceptInvitation(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)

class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)

class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)
