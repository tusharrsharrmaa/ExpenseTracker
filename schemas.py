from datetime import date , datetime
from typing import Annotated, Literal , Optional
from enum import Enum
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field
)
class PaymentMethod(str, Enum):
    CASH = "Cash"
    UPI = "UPI"
    CARD = "Card"
    NET_BANKING = "Net Banking"


# ==========================================
# CUSTOM VALIDATORS
# ==========================================

def clean_category(v: str) -> str:
    v = v.strip().lower()

    if not v:
        raise ValueError("Category cannot be empty")

    if v.isdigit():
        raise ValueError("Category must be text, not a number")

    return v


def clean_email(v: str) -> str:
    return v.strip().lower()


# ==========================================
# REUSABLE VALIDATION TYPES
# ==========================================

Amount = Annotated[
    float,
    Field(
        gt=0,
        le=10_000_000,
        allow_inf_nan=False
    )
]

Category = Annotated[
    str,
    Field(min_length=1, max_length=50),
    AfterValidator(clean_category)
]


Email = Annotated[
    EmailStr,
    AfterValidator(clean_email)
]

Password = Annotated[
    str,
    Field(min_length=4, max_length=72)
]

Username = Annotated[
    str,
    Field(
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$"
    ),
    AfterValidator(lambda v: v.strip().lower())
]


# ==========================================
# EXPENSE SCHEMAS
# ==========================================

class ExpenseCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    title: str | None = Field(
        default=None,
        max_length=100
    )

    amount: Amount

    category: Category

    expense_date: date | None = None
    payment_method: PaymentMethod = PaymentMethod.CASH
    
    note: str | None = Field(
        default = None,
        max_length = 255
    )


class ExpenseUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    title: str | None = Field(
        default=None,
        max_length=100
    )

    amount: Amount | None = None

    category: Category | None = None

    expense_date: date | None = None
    payment_method: Optional[PaymentMethod] = None

    note: str | None = Field(
        default=None,
        max_length=255
    )


class ExpenseOut(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    title: str | None
    amount: float
    category: str
    user_ID: int
    expense_date: date
    payment_method: str
    note: str | None
    created_at: datetime
    updated_at: datetime
    payment_method: PaymentMethod

# ==========================================
# USER SCHEMAS
# ==========================================

class UserCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )

    username: Username

    email: Email

    password: Password


class UserUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    email: Email | None = None

    password: Password | None = None


class UserOut(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    name: str
    username: str
    email: str


# ==========================================
# AUTHENTICATION SCHEMAS
# ==========================================

class LoginRequest(BaseModel):

    email: Email

    password: str


class Token(BaseModel):

    access_token: str

    token_type: str
