import streamlit as st
import pandas as pd
from database.models import Expense, Department, ExpenseStatus, User
from services.budget_service import get_global_budget, get_department_budget, get_department_spend
from sqlalchemy import func

def display_dashboard(db):
    st.title("Dashboard")
    st.write(f"Welcome, {st.session_state.user_name}! Role: **{st.session_state.role}**")
    
    # Platform-wide metrics for Admin/Super Admin
    if st.session_state.role in ["Super Admin", "Finance Admin"]:
        st.subheader("Platform Overview")
        m_col1, m_col2, m_col3 = st.columns(3)
        
        global_limit = get_global_budget(db)
        total_spend = calculate_platform_spend(db)
        
        # Fallback to sum of depts if global not explicitly set
        if global_limit <= 0:
            departments = db.query(Department).all()
            total_limit = sum(get_department_budget(db, d.id) for d in departments)
        else:
            total_limit = global_limit
            
        variance = total_limit - total_spend
        
        m_col1.metric("Global Budget Limit", f"₹{total_limit:.2f}")
        m_col2.metric("Total Platform Spend", f"₹{total_spend:.2f}")
        m_col3.metric("Global Balance", f"₹{variance:.2f}", delta=f"₹{variance:.2f}", delta_color="normal")
        st.markdown("---")

    st.subheader("Personal Overview")
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Your Total Expenses", f"₹{calculate_my_expenses(db):.2f}")
    
    if st.session_state.role in ["Manager", "Finance Admin", "Super Admin"]:
        with col2:
            st.metric("Pending Approvals", count_pending_approvals(db))
            
    st.markdown("---")
    st.subheader("Recent Activity")
    show_recent_activity(db)

def calculate_my_expenses(db):
    result = db.query(func.sum(Expense.amount)).filter(Expense.user_id == st.session_state.user_id).scalar()
    return float(result or 0.0)

def count_pending_approvals(db):
    if st.session_state.role == "Manager":
       # Pending in their department
       return db.query(func.count(Expense.id)).join(User).filter(
           User.department_id == st.session_state.department_id,
           Expense.status == ExpenseStatus.PENDING
       ).scalar()
    elif st.session_state.role in ["Finance Admin", "Super Admin"]:
       # All pending anywhere or pending finance admin review
       # Assuming manager approved means waiting for finance admin. For simplicity, all pending or specific statuses
       return db.query(func.count(Expense.id)).filter(
           Expense.status == ExpenseStatus.PENDING
       ).scalar()

def calculate_platform_spend(db):
    result = db.query(func.sum(Expense.amount)).filter(Expense.status == ExpenseStatus.APPROVED).scalar()
    return float(result or 0.0)

def show_recent_activity(db):
    # My recent 5 expenses
    expenses = db.query(Expense).filter(Expense.user_id == st.session_state.user_id).order_by(Expense.created_at.desc()).limit(5).all()
    if expenses:
        data = [{
            "Date": e.expense_date.strftime("%Y-%m-%d"),
            "Title": e.title,
            "Amount": f"₹{e.amount:.2f}",
            "Status": str(e.status).capitalize() if isinstance(e.status, str) else e.status.value.capitalize()
        } for e in expenses]
        st.table(pd.DataFrame(data))
    else:
        st.info("No recent expenses found.")
