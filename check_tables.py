from database.db import engine
from sqlalchemy import inspect
import os

print("Connecting to database to check tables...")
try:
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"Tables found in database: {tables}")
    if not tables:
        print("DATABASE_IS_EMPTY")
    elif "users" in tables:
        print("USERS_TABLE_EXISTS")
    else:
        print("USERS_TABLE_MISSING")
except Exception as e:
    print(f"Error: {e}")
