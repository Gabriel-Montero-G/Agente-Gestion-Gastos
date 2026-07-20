from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class TransactionInput(BaseModel):
    account_id: str
    date: date
    original_description: str = Field(min_length=1)
    amount_clp: int = Field(gt=0)
    direction: Literal["expense", "income"]

