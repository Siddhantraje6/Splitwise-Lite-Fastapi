from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


class ExpenseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    description: str = Field(min_length=1, max_length=255)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    paid_by: int 
    participant_ids: list[int] = Field(min_length=1)
    expense_date: date | None = None 

    @field_validator("participant_ids")
    @classmethod
    def no_duplicate_participants(cls, value: list[int]):
        if len(set(value)) != len(value):
            raise ValueError("participant_ids must not contain duplicates")
        return value 
    

    @model_validator(mode="after")
    def amount_covers_participants(self):
        if self.amount < Decimal("0.01") * len(self.participant_ids):
            raise ValueError("amount is too small to give every participant 0.01")
        return self 
    

class SplitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
     
    user_id: int
    amount: Decimal


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    group_id: int 
    paid_by: int 
    amount: Decimal 
    description: str 
    expense_date: date 
    created_at: datetime 
    splits: list[SplitRead]


class ExpenseList(BaseModel):
    items: list[ExpenseRead]
    total: int 
    limit: int 
    offset: int