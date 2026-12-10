from sqlalchemy import create_engine, text

# Render dashboard -> your PostgreSQL -> Connect -> External Database URL
URL = "paste-external-url-here"   # must start with postgresql://

engine = create_engine(URL)

with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT column_name, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'expenses'
    """))
    for r in rows:
        print(r)