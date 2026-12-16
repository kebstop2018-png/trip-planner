from datetime import datetime
from uuid import UUID
from app.schemas.common import Input, Output, Username


class Send(Input):
    username: Username


class InviteOut(Output):
    id: UUID
    trip_id: UUID
    inviter_id: UUID
    invitee_id: UUID
    status: str
    expires_at: datetime
    created_at: datetime
    responded_at: datetime | None
