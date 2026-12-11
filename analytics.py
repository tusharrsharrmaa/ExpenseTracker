# analytics.py
import io
import pandas as pd


def expenses_to_df(expenses) -> pd.DataFrame:
    """Turn a list of SQLAlchemy Expense rows into a DataFrame."""
    rows = [
        {
            "title": e.title,
            "amount": float(e.amount),   # Decimal -> float
            "category": e.category,
            "expense_date": e.expense_date,
        }
        for e in expenses
    ]
    df = pd.DataFrame(rows)
    if not df.empty:
        df["expense_date"] = pd.to_datetime(df["expense_date"])
    return df


def category_summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    result = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    return result.round(2).to_dict()


def monthly_summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    result = df.groupby(df["expense_date"].dt.to_period("M"))["amount"].sum()
    return {str(month): round(total, 2) for month, total in result.items()}


def to_csv_buffer(df: pd.DataFrame) -> io.StringIO:
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    return buffer