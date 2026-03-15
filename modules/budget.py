import streamlit as st
import datetime
from database.models import Department
from services.budget_service import allocate_budget, get_department_spend, get_department_budget, set_global_budget, get_global_budget
import pandas as pd

def budget_ui(db):
    st.title("Budget Management")
    
    if st.session_state.role not in ["Super Admin", "Finance Admin", "Manager", "Employee"]:
        st.error("You do not have permission to view budgets.")
        return

    # Super Admins and Finance Admins can allocate budgets
    if st.session_state.role in ["Super Admin", "Finance Admin"]:
        st.subheader("Global Platform Budget Limit")
        if st.session_state.role == "Super Admin":
            current_global = get_global_budget(db)
            with st.form("global_budget_form"):
                global_amt = st.number_input("Set Overall Global Budget Limit (₹)", min_value=0.0, step=100.0, value=current_global)
                if st.form_submit_button("Update Global Limit"):
                    set_global_budget(db, global_amt)
                    
                    # Audit Log
                    from database.models import AuditLog
                    db.add(AuditLog(user_id=st.session_state.user_id, action="UPDATE", entity="BUDGET", entity_id=0))
                    db.commit()
                    
                    st.toast(f"Global Budget updated to ₹{global_amt}", icon="✅")
                    st.rerun()
                    
        st.markdown("---")
        st.subheader("Allocate Department Budget")
        departments = db.query(Department).all()
        dept_map = {d.name: d.id for d in departments}

        with st.form("allocate_budget_form"):
            dept_name = st.selectbox("Department", options=list(dept_map.keys()))
            amount = st.number_input("Budget Amount (₹)", min_value=0.0, step=100.0)
            col1, col2 = st.columns(2)
            with col1:
                period_start = st.date_input("Start Date", datetime.date.today())
            with col2:
                # Default 1 year ahead
                period_end = st.date_input("End Date", datetime.date.today() + datetime.timedelta(days=365))
                
            submitted = st.form_submit_button("Allocate Budget")
            if submitted:
                # Convert dates to datetime
                start_dt = datetime.datetime.combine(period_start, datetime.datetime.min.time())
                end_dt = datetime.datetime.combine(period_end, datetime.datetime.max.time())
                
                allocate_budget(db, dept_map[dept_name], amount, start_dt, end_dt)
                
                # Audit Log
                from database.models import AuditLog
                db.add(AuditLog(user_id=st.session_state.user_id, action="CREATE", entity="BUDGET", entity_id=dept_map[dept_name]))
                db.commit()
                
                st.toast(f"Successfully allocated ₹{amount} to {dept_name}", icon="✅")
                st.rerun()

    # View Budget vs Spend
    st.subheader("Department Budget Overview")
    departments = db.query(Department).all()
    
    data = []
    for d in departments:
        # If Manager or Employee, only show their department
        if st.session_state.role in ["Manager", "Employee"] and d.id != st.session_state.department_id:
            continue
            
        limit = get_department_budget(db, d.id)
        spend = get_department_spend(db, d.id)
        variance = limit - spend
        
        data.append({
            "Department": d.name,
            "Total Budget Limit": f"₹{limit:.2f}",
            "Current Spend (Approved)": f"₹{spend:.2f}",
            "Variance": f"₹{variance:.2f}"
        })

    if data:
        st.table(pd.DataFrame(data))
        
        # Add Global Budget for Super Admin
        if st.session_state.role == "Super Admin":
            st.markdown("---")
            st.subheader("Global Platform Budget Overview")
            
            global_limit = get_global_budget(db)
            total_spend = sum(get_department_spend(db, d.id) for d in departments)
            
            total_limit = global_limit if global_limit > 0 else sum(get_department_budget(db, d.id) for d in departments)
            total_variance = total_limit - total_spend
            
            metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
            metrics_col1.metric("Global Budget Limit", f"₹{total_limit:.2f}")
            metrics_col2.metric("Global Actual Spend", f"₹{total_spend:.2f}")
            metrics_col3.metric("Global Variance", f"₹{total_variance:.2f}")
    else:
        st.info("No budget data available.")
