from datetime import date, datetime
from typing import Annotated
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field
)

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

# CHANGED: minimum 8 characters (was 4), same as the rule on the web page
Password = Annotated[
    str,
    Field(min_length=8, max_length=72)
]

# ==========================================
# EXPENSE SCHEMAS
# ==========================================

class ExpenseCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    # CHANGED: title is now required (the database column cannot be empty)
    title: str = Field(
        min_length=2,
        max_length=100
    )

    amount: Amount

    category: Category

    expense_date: date | None = None


    note: str | None = Field(
        default=None,
        max_length=255
    )


class ExpenseUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    amount: Amount | None = None

    category: Category | None = None

    expense_date: date | None = None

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
    note: str | None
    is_deleted: bool
    deleted_at: datetime | None = None   # NEW
    created_at: datetime
    updated_at: datetime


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