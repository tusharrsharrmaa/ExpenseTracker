import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Load the .env file (assuming you set this up!)
load_dotenv()
URL = os.getenv("DATABASE_URL")

# Create connection
engine = create_engine(URL)

# --- NEW PANDAS CODE ---
print("Loading data into pandas...")

# Query the database
query = "SELECT * FROM expenses"

# Read directly into a DataFrame
df = pd.read_sql(query, engine)

# 1. Show the first 5 rows
print("\n--- First 5 rows ---")
print(df.head())

# 2. Show basic info (column types, how many non-null values)
print("\n--- DataFrame Info ---")
print(df.info())

# 3. Do some pandas magic! (Example: Total amount spent per category)
print("\n--- Total Amount by Category ---")
summary = df.groupby("category")["amount"].sum()
print(summary)