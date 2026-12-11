import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from dotenv import load_dotenv
from sqlalchemy import create_engine

# --- 1. LOAD ENVIRONMENT VARIABLES ---
# This reads your .env file exactly like database.py does
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set in your .env file!")

# Fix the postgres:// issue just like your database.py
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# --- 2. CONNECT AND LOAD DATA ---
print("Connecting to your PostgreSQL database...")
engine = create_engine(DATABASE_URL)

# Read the 'expenses' table directly into Pandas
query = "SELECT * FROM expenses"
df = pd.read_sql_query(query, engine)

print("\n--- First 5 rows of your actual expenses ---")
print(df[['title', 'amount', 'category', 'expense_date']].head())

# --- 3. CLEAN DATA ---
# Remove deleted expenses
df_clean = df[df['is_deleted'] == False].copy()

# Drop any rows where amount is missing
df_clean = df_clean.dropna(subset=['amount'])

# --- 4. GROUP DATA ---
# Group by category and sum the amounts
grouped_category = df_clean.groupby('category')['amount'].sum().reset_index()
grouped_category = grouped_category.sort_values(by='amount', ascending=False)

print("\n--- Total Spent per Category ---")
print(grouped_category)

# --- 5. VISUALIZE (Two Charts) ---
fig, axes = plt.subplots(1, 2, figsize=(15, 6))

# Chart 1: Bar chart of expenses by category
sns.barplot(x='category', y='amount', data=grouped_category, ax=axes[0], palette="viridis")
axes[0].set_title("Total Expenses by Category")
axes[0].set_xlabel("Category")
axes[0].set_ylabel("Total Amount")
axes[0].tick_params(axis='x', rotation=45)

# Chart 2: Line chart of expenses over time
# Convert 'expense_date' to a real datetime object
df_clean['expense_date'] = pd.to_datetime(df_clean['expense_date'])

# Group by month
monthly_expenses = df_clean.groupby(df_clean['expense_date'].dt.to_period('M'))['amount'].sum().reset_index()
monthly_expenses['expense_date'] = monthly_expenses['expense_date'].astype(str) 

sns.lineplot(x='expense_date', y='amount', data=monthly_expenses, ax=axes[1], marker='o', color='red')
axes[1].set_title("Expenses Over Time (Monthly)")
axes[1].set_xlabel("Month")
axes[1].set_ylabel("Total Spent")
axes[1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.show()