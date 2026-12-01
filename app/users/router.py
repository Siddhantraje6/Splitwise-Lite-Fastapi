from fastapi import APIRouter 

from app.auth.dependencies import CurrentUser
from app.users.schemas import UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
async def read_current_user(current_user: CurrentUser):
    return current_user