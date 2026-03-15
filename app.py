import streamlit as st
from database.db import get_db
from services.init_db_service import ensure_db_initialized
from modules.auth import init_auth_state, authenticate_ui, logout
from modules.dashboard import display_dashboard
from modules.budget import budget_ui
from modules.expense import expense_ui
from modules.approval import approval_ui
from modules.reports import reports_ui
from modules.users import user_management_ui

st.set_page_config(page_title="Expense Tracker", page_icon="💸", layout="wide")

def main():
    ensure_db_initialized()
    db = next(get_db())
    init_auth_state(db)

    if not st.session_state.authenticated:
        authenticate_ui(db)
        return

    # Sidebar Navigation
    st.sidebar.title("Navigation")
    st.sidebar.write(f"Logged in as: **{st.session_state.user_name}**")
    st.sidebar.write(f"Role: **{st.session_state.role}**")
    st.sidebar.markdown("---")
    
    # Navigation options based on Role
    menu_options = []
    
    # Hide Dashboard for Employees
    if st.session_state.role in ["Manager", "Finance Admin", "Super Admin", "Auditor"]:
        menu_options.append("Dashboard")
        
    menu_options.append("Submit Expenses")
    
    if st.session_state.role in ["Manager", "Finance Admin", "Super Admin"]:
        menu_options.append("Approvals")
        
    # Employees can view their own department budget; others see more broader budgets
    if st.session_state.role in ["Super Admin", "Finance Admin", "Manager", "Employee"]:
        menu_options.append("Budgets")
        
    if st.session_state.role in ["Super Admin", "Finance Admin", "Auditor"]:
        menu_options.append("Reports")
        
    if st.session_state.role in ["Super Admin"]:
        menu_options.append("User Management")
        
    choice = st.sidebar.radio("Go to:", menu_options)
    
    if st.sidebar.button("Logout", key="logout_btn"):
        # Log out action
        from database.models import AuditLog
        db.add(AuditLog(user_id=st.session_state.user_id, action="LOGOUT", entity="USER", entity_id=st.session_state.user_id))
        db.commit()
        logout()
        
    # Page Routing
    if choice == "Dashboard":
        display_dashboard(db)
    elif choice == "Submit Expenses":
        expense_ui(db)
    elif choice == "Approvals":
        approval_ui(db)
    elif choice == "Budgets":
        budget_ui(db)
    elif choice == "Reports":
        reports_ui(db)
    elif choice == "User Management":
        user_management_ui(db)

if __name__ == "__main__":
    main()
