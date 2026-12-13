from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, ConfigDict, Field, model_validator


class BalanceRead(BaseModel):
    user_id: int 
    name: str 
    email: EmailStr
    net: Decimal # positive is owed money, negative is owes money


class SettlementCreate(BaseModel):
    from_user_id: int
    to_user_id: int
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

    @model_validator(mode="after")
    def defferent_users(self):
        if self.from_user_id == self.to_user_id:
            raise ValueError("from_user_id and to_user_id must be different")
        return self 
    

class SettlementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    group_id: int
    from_user_id: int 
    to_user_id: int 
    amount: Decimal 
    created_at: datetime


class SettlementList(BaseModel):
    items: list[SettlementRead]
    total: int 
    limit: int 
    offset: int 


class TransferRead(BaseModel):
    from_user_id: int 
    from_name: str 
    to_user_id: int 
    to_name: str 
    amount: Decimal 