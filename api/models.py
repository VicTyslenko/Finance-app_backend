from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

class CreateUser(BaseModel):
    """What the client sends to sign up."""

    name: str = Field(min_length=2, max_length=255)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8)

class LoginRequest(BaseModel):
    """What the client sends to log in."""

    email: str
    password: str

class User(BaseModel):
    user_id: int
    email: str
    full_name: str
    created_at: datetime
    balance: float

class AuthResponse(BaseModel):
    """Returned by signup and login: the token plus who it belongs to."""

    access_token: str
    token_type: str = "bearer"
    user: User

class Counterparty(BaseModel):
   counterparty_id:int
   name:str
   slug:str
   avatar_url:str | None = None
   kind:str
   created_at: datetime

class Transaction(BaseModel):
    """A ledger row joined to its counterparty, shaped for the UI."""

    transaction_id: int
    counterparty: str
    counterparty_slug: str
    avatar_url: str
    category: str
    amount: float  # float, not Decimal: Pydantic serialises Decimal as a JSON string
    occurred_at: datetime

class BudgetCreate(BaseModel):
    """What the client sends to create a budget."""

    category: str
    maximum_spend: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    theme: str

class Budget(BaseModel):
    """A budget row as returned to the UI."""

    budget_id: int
    category: str
    maximum_spend: float # float, not Decimal - same reason as Transaction.amount
    theme: str
    created_at: datetime 

class PotCreate(BaseModel):
    """What the client sends to create or replace a pot."""

    name: str = Field(min_length=1, max_length=30)
    target: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    theme: str

class Pot(BaseModel):
    """A pot row as returned to the UI."""

    pot_id: int
    name: str
    target: float
    total: float
    theme: str
    created_at: datetime

class PotMove(BaseModel):
    """Money moved between the balance and a pot."""

    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

class RecurringBill(BaseModel):
    """A recurring bill joined to its counterparty, shaped for the UI."""

    bill_id: int
    counterparty: str
    counterparty_slug: str
    avatar_url: str
    category: str
    amount: float  # float, not Decimal - same reason as Transaction.amount
    due_day: int
    paid: bool  # a matching payment exists in this month's transactions
