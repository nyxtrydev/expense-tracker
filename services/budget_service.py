from sqlalchemy.orm import Session
from database.models import Budget, Department, Expense, ExpenseStatus, User, Setting
from sqlalchemy import func
from datetime import datetime

def allocate_budget(db: Session, department_id: int, allocated_amount: float, period_start: datetime, period_end: datetime) -> Budget:
    # Check if a budget already exists for this period, or create new
    new_budget = Budget(
        department_id=department_id,
        allocated_amount=allocated_amount,
        period_start=period_start,
        period_end=period_end
    )
    db.add(new_budget)
    
    # Update department's current overall budget limit
    department = db.query(Department).filter(Department.id == department_id).first()
    if department:
        department.budget_limit += allocated_amount
        
    db.commit()
    db.refresh(new_budget)
    return new_budget

def get_department_spend(db: Session, department_id: int) -> float:
    # Get total amount of APPROVED expenses for this department
    result = db.query(func.sum(Expense.amount)).join(User).filter(
        User.department_id == department_id,
        Expense.status == ExpenseStatus.APPROVED
    ).scalar()
    
    return float(result or 0.0)

def get_department_budget(db: Session, department_id: int) -> float:
    department = db.query(Department).filter(Department.id == department_id).first()
    return float(department.budget_limit if department else 0.0)

def set_global_budget(db: Session, amount: float):
    setting = db.query(Setting).filter(Setting.key == "GLOBAL_BUDGET").first()
    if setting:
        setting.value = str(amount)
    else:
        setting = Setting(key="GLOBAL_BUDGET", value=str(amount))
        db.add(setting)
    db.commit()

def get_global_budget(db: Session) -> float:
    setting = db.query(Setting).filter(Setting.key == "GLOBAL_BUDGET").first()
    if setting and setting.value:
        try:
            return float(setting.value)
        except ValueError:
            return 0.0
    return 0.0
