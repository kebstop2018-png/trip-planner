from datetime import datetime
from uuid import UUID
from app.schemas.common import Output


class MemberOut(Output):
    user_id: UUID
    username: str
    display_name: str
    role: str
    joined_at: datetime
