from decimal import Decimal

from pydantic import BaseModel, EmailStr


class BalanceRead(BaseModel):
    user_id: int 
    name: str 
    email: EmailStr
    net: Decimal # positive is owed money, negative is owes money