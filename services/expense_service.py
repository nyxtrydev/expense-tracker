import os
import uuid
import shutil
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import Expense, BillFile, ExpenseStatus, Department, Budget
from database.db import BASE_DIR
from supabase import create_client, Client

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

UPLOAD_DIR = os.path.join(BASE_DIR, "..", "uploads", "bills")

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

def submit_expense(
    db: Session, 
    user_id: int, 
    title: str, 
    amount: float, 
    category: str, 
    description: str, 
    expense_date: datetime, 
    uploaded_file_obj=None,
    original_file_name: str = None,
    mime_type: str = None
) -> Expense:
    """
    Submits a new expense, saves the uploaded bill file asynchronously, and records to DB.
    """
    new_expense = Expense(
        user_id=user_id,
        title=title,
        amount=amount,
        category=category,
        description=description,
        expense_date=expense_date,
        status=ExpenseStatus.PENDING
    )
    db.add(new_expense)
    db.flush() # flush to get the expense ID

    if uploaded_file_obj and original_file_name:
        # Generate a unique file name
        ext = os.path.splitext(original_file_name)[1]
        stored_name = f"{uuid.uuid4()}{ext}"
        
        if supabase:
            # Upload to Supabase Storage 'bills' bucket
            file_bytes = uploaded_file_obj.getvalue()
            supabase.storage.from_("bills").upload(
                file=file_bytes, 
                path=stored_name, 
                file_options={"content-type": mime_type or "application/octet-stream"}
            )
            file_path = supabase.storage.from_("bills").get_public_url(stored_name)
        else:
            file_path = os.path.join(UPLOAD_DIR, stored_name)
            # Write to physical disk
            with open(file_path, "wb") as f:
                f.write(uploaded_file_obj.getbuffer())
        
        # Relative or absolute path? Relative to the app is better for db portability, 
        # but let's store the absolute/relative standard. We'll store just the file name and join on read.
        new_bill_file = BillFile(
            expense_id=new_expense.id,
            original_name=original_file_name,
            stored_name=stored_name,
            file_path=file_path,
            mime_type=mime_type or "application/octet-stream"
        )
        new_expense.bill_path = file_path # for quick access
        db.add(new_bill_file)

    db.commit()
    db.refresh(new_expense)
    return new_expense

def get_expenses_for_user(db: Session, user_id: int):
    return db.query(Expense).filter(Expense.user_id == user_id).all()

def get_pending_expenses_by_department(db: Session, department_id: int):
    # Depending on complex queries, join with User
    from database.models import User
    return db.query(Expense).join(User).filter(
        User.department_id == department_id,
        Expense.status == ExpenseStatus.PENDING
    ).all()
