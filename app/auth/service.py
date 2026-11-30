from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.users.models import User
from app.users.service import get_user_by_email

# Used to burn the same CPU time when the email doesn't exist (see notes)
_DUMMY_HASH = hash_password("dummy-password-for-timing")


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str
) -> User | None:
    user = await get_user_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None 
    if not verify_password(password, user.hashed_password):
        return None 
    return user 