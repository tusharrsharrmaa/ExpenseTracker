import logging
from typing import List, Optional
import numpy as np
import analytics
from fastapi.responses import StreamingResponse

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from session import get_db
import models

from schemas import ExpenseCreate, ExpenseUpdate, ExpenseOut
from exceptions import BusinessRuleError
from routers.auth import get_current_user

# --- MATPLOTLIB IMPORTS ---
import io
import base64
import matplotlib
matplotlib.use('Agg') # MUST be before pyplot
import matplotlib.pyplot as plt
import seaborn as sns
# --------------------------

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/expenses",
    tags=["Expenses"]
)

# ==========================================
# HELPER FUNCTION
# ==========================================
def get_user_expense(db: Session, expense_id: int, user_id: int):
    expense = (
        db.query(models.Expense)
        .filter(
            models.Expense.id == expense_id,
            models.Expense.user_ID == user_id
        )
        .first()
    )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    return expense

def fetch_active_expenses(db: Session, user_id: int):
    try:
        return (
            db.query(models.Expense)
            .filter(
                models.Expense.user_ID == user_id,
                models.Expense.is_deleted == False
            )
            .all()
        )
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while fetching expenses for analytics")
        raise HTTPException(status_code=500, detail="Database error while fetching expenses")


# ==========================================
# 1. CREATE EXPENSE
# ==========================================
@router.post("/", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        values = data.model_dump()
        values["user_ID"] = current_user.id 
        
        if values.get("expense_date") is None or values.get("expense_date") == "":
            values.pop("expense_date", None)

        expense = models.Expense(**values)
        db.add(expense)
        db.commit()
        db.refresh(expense)
        return expense
        
    except Exception as e:
        db.rollback()
        print("🔥 THE REAL ERROR IS:", repr(e))
        raise HTTPException(status_code=500, detail="Database error while creating expense")

# ==========================================
# 2. LIST AND FILTER EXPENSES
# ==========================================
@router.get("/", response_model=List[ExpenseOut])
def list_expenses(
    amount: Optional[float] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if amount is not None and amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    if min_amount is not None and min_amount < 0:
        raise HTTPException(status_code=400, detail="Minimum amount cannot be negative")
    if max_amount is not None and max_amount < 0:
        raise HTTPException(status_code=400, detail="Maximum amount cannot be negative")
    if (min_amount is not None and max_amount is not None and min_amount > max_amount):
        raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

    try:
        query = db.query(models.Expense).filter(
            models.Expense.user_ID == current_user.id,
            models.Expense.is_deleted == False 
        )

        if amount is not None:
            query = query.filter(models.Expense.amount == amount)
        if min_amount is not None:
            query = query.filter(models.Expense.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(models.Expense.amount <= max_amount)
        if category is not None:
            category = category.strip()
            if not category:
                raise HTTPException(status_code=400, detail="Category cannot be empty")
            query = query.filter(models.Expense.category.ilike(f"%{category}%"))

        expenses = query.order_by(
            models.Expense.expense_date.desc(),
            models.Expense.id.desc()
        ).all()
        return expenses
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while fetching expenses")
        raise HTTPException(status_code=500, detail="Database error while fetching expenses")


# ==========================================
# 3. CUSTOM ROUTES (MUST BE BEFORE /{expense_id})
# ==========================================

# --- INSIGHTS ---
@router.get("/insights")
def expense_insights(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        rows = (
            db.query(models.Expense.amount)
            .filter(
                models.Expense.user_ID == current_user.id,
                models.Expense.is_deleted == False
            )
            .all()
        )
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while fetching insights")

    if len(rows) < 3:
        return {"message": "Add at least 3 expenses to see insights"}

    amounts = np.array([float(r.amount) for r in rows])
    avg = amounts.mean()
    std = amounts.std()

    return {
        "count": len(amounts),
        "total": round(float(amounts.sum()), 2),
        "average": round(float(avg), 2),
        "median": round(float(np.median(amounts)), 2),
        "highest": round(float(amounts.max()), 2),
        "unusual_expenses": amounts[amounts > avg + 2 * std].tolist(),
    }

# --- PANDAS SUMMARIES ---
@router.get("/summary/category")
def summary_by_category(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return analytics.category_summary(df)

@router.get("/summary/monthly")
def summary_monthly(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return analytics.monthly_summary(df)

# --- EXPORT CSV ---
@router.get("/export")
def export_csv(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return StreamingResponse(
        analytics.to_csv_buffer(df),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses.csv"},
    )

# --- TRASH ---
@router.get("/trash", response_model=List[ExpenseOut])
def view_trash(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return db.query(models.Expense).filter(
        models.Expense.user_ID == current_user.id,
        models.Expense.is_deleted == True
    ).all()

# --- RESTORE ---
@router.post("/{expense_id}/restore", response_model=ExpenseOut)
def restore_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    expense = db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.user_ID == current_user.id,
        models.Expense.is_deleted == True
    ).first()
    
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found in Trash")
        
    expense.is_deleted = False
    db.commit()
    db.refresh(expense)
    return expense

# --- MATPLOTLIB CHART ---
@router.get("/chart/image")
def get_chart_image(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    expenses = fetch_active_expenses(db, current_user.id)
    
    if not expenses:
        raise HTTPException(status_code=404, detail="No expenses to chart")

    df = analytics.expenses_to_df(expenses)
    
    # FIX: Convert Decimal to Float for Seaborn
    df['amount'] = df['amount'].astype(float)

    grouped = df.groupby('category')['amount'].sum().reset_index()

    plt.figure(figsize=(8, 4))
    sns.barplot(x='category', y='amount', data=grouped, palette="viridis" , legend = False)
    plt.title("Expenses by Category")
    plt.xticks(rotation=45)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close() 
    buf.seek(0)
    
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    return {"image": f"data:image/png;base64,{img_base64}"}


# ==========================================
# 4. DYNAMIC ROUTES (MUST BE AT THE BOTTOM)
# ==========================================

@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        expense = get_user_expense(db, expense_id, current_user.id)
        return expense
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while fetching expense")

@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, data: ExpenseUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        expense = get_user_expense(db, expense_id, current_user.id)
        changes = data.model_dump(exclude_unset=True)
        changes.pop("user_ID", None)

        if not changes:
            raise BusinessRuleError("Nothing to update")

        for field in ("amount", "category", "expense_date"):
            if field in changes and changes[field] is None:
                raise BusinessRuleError(f"{field} cannot be empty")

        if "amount" in changes and changes["amount"] <= 0:
            raise BusinessRuleError("Amount must be greater than zero")

        if "category" in changes and not changes["category"].strip():
            raise BusinessRuleError("Category cannot be empty")

        for field, value in changes.items():
            setattr(expense, field, value)

        db.commit()
        db.refresh(expense)
        return expense
    except HTTPException:
        raise
    except BusinessRuleError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while updating expense")
        raise HTTPException(status_code=500, detail="Database error while updating expense")

@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    try:
        expense = get_user_expense(db, expense_id, current_user.id)
        expense.is_deleted = True
        db.commit()
        return None
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while deleting expense")
        raise HTTPException(status_code=500, detail="Database error while deleting expense")