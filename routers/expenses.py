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
        # 1. Get the data from the request
        values = data.model_dump()
        
        # 2. Force the user_ID to come from the logged-in user, not the request body
        values["user_ID"] = current_user.id 
        
        # 3. Clean up the date if it's empty
        if values.get("expense_date") is None or values.get("expense_date") == "":
            values.pop("expense_date", None)

        # 4. Create and save to database
        expense = models.Expense(**values)
        db.add(expense)
        db.commit()
        db.refresh(expense)
        return expense
        
    except Exception as e: # Changed from SQLAlchemyError to Exception to catch everything
        db.rollback()
        print("🔥 THE REAL ERROR IS:", repr(e)) # THIS WILL PRINT TO YOUR TERMINAL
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
    # (Your existing validation logic remains here...)
    if amount is not None and amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    if min_amount is not None and min_amount < 0:
        raise HTTPException(status_code=400, detail="Minimum amount cannot be negative")
    if max_amount is not None and max_amount < 0:
        raise HTTPException(status_code=400, detail="Maximum amount cannot be negative")
    if (min_amount is not None and max_amount is not None and min_amount > max_amount):
        raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

    try:
        # 👇 FIX: Added is_deleted == False so trashed items don't show up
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
# 2B. EXPENSE INSIGHTS (NumPy)
# ==========================================
@router.get("/insights")
def expense_insights(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        # 👇 FIX: Added is_deleted == False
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

# ==========================================
# 2B-2. PANDAS SUMMARIES AND EXPORT
# ==========================================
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


@router.get("/summary/category")
def summary_by_category(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return analytics.category_summary(df)


@router.get("/summary/monthly")
def summary_monthly(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return analytics.monthly_summary(df)


@router.get("/export")
def export_csv(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    df = analytics.expenses_to_df(fetch_active_expenses(db, current_user.id))
    return StreamingResponse(
        analytics.to_csv_buffer(df),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses.csv"},
    )

# ==========================================
# 2C. VIEW TRASH
# ==========================================
@router.get("/trash", response_model=List[ExpenseOut])
def view_trash(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return db.query(models.Expense).filter(
        models.Expense.user_ID == current_user.id,
        models.Expense.is_deleted == True
    ).all()

# ==========================================
# 2D. RESTORE FROM TRASH
# ==========================================
@router.post("/{expense_id}/restore", response_model=ExpenseOut)
def restore_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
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

# ==========================================
# 3. GET SINGLE EXPENSE
# ==========================================
@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        expense = get_user_expense(db, expense_id, current_user.id)
        return expense
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while fetching expense")

# ==========================================
# 4. UPDATE EXPENSE
# ==========================================
@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    data: ExpenseUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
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

# ==========================================
# 5. DELETE EXPENSE (SOFT DELETE)
# ==========================================
@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        expense = get_user_expense(db, expense_id, current_user.id)
        
        # 👇 FIX: Soft delete instead of db.delete()
        expense.is_deleted = True
        db.commit()
        
        return None
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error while deleting expense")
        raise HTTPException(status_code=500, detail="Database error while deleting expense")
    
# ==========================================
# 6. GENERATE MATPLOTLIB CHART
# ==========================================
import io
import base64
import matplotlib
matplotlib.use('Agg') # MUST be before importing pyplot
import matplotlib.pyplot as plt
import seaborn as sns

@router.get("/chart/image")
def get_chart_image(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    # 1. Get data using your existing helper
    expenses = fetch_active_expenses(db, current_user.id)
    df = analytics.expenses_to_df(expenses)
    
    if df.empty:
        raise HTTPException(status_code=404, detail="No expenses to chart")

    # 2. Group by category and sum
    grouped = df.groupby('category')['amount'].sum().reset_index()

    # 3. Create the plot
    plt.figure(figsize=(8, 4))
    sns.barplot(x='category', y='amount', data=grouped, palette="viridis")
    plt.title("Expenses by Category")
    plt.xticks(rotation=45)
    plt.tight_layout()

    # 4. Save to memory buffer (Not a file!)
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close() # Free up memory
    buf.seek(0)
    
    # 5. Encode as base64
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')

    # 6. Return as data URI
    return {"image": f"data:image/png;base64,{img_base64}"}