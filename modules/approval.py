import streamlit as st
import pandas as pd
from database.models import Expense, ExpenseStatus, Approval, User

def approval_ui(db):
    st.title("Expense Approvals")
    
    if st.session_state.role not in ["Manager", "Finance Admin", "Super Admin"]:
        st.error("You do not have permission to access approvals.")
        return
        
    st.subheader("Pending Expenses")
    
    # Fetch relevant pending expenses
    query = db.query(Expense).join(User).filter(Expense.status == ExpenseStatus.PENDING)
    
    if st.session_state.role == "Manager":
        # Managers only see their department's expenses
        query = query.filter(User.department_id == st.session_state.department_id)
        
    pending_expenses = query.all()
    
    if not pending_expenses:
        st.info("No pending expenses to approve.")
        return
        
    for exp in pending_expenses:
        with st.expander(f"{exp.user.name} - {exp.title} (₹{exp.amount:.2f}) - {exp.expense_date.strftime('%Y-%m-%d')}"):
            st.write(f"**Category:** {exp.category}")
            st.write(f"**Description:** {exp.description}")
            if exp.bill_path:
                if exp.bill_path.startswith("http"):
                    st.link_button("View / Download Attached Bill (Supabase)", exp.bill_path)
                else:
                    import os
                    if os.path.exists(exp.bill_path):
                        with open(exp.bill_path, "rb") as file:
                            st.download_button(
                                label=f"Download Attached Bill",
                                data=file,
                                file_name=os.path.basename(exp.bill_path),
                                mime="application/octet-stream",
                                key=f"dl_bill_adm_{exp.id}"
                            )
                    else:
                        st.warning("Bill file missing from disk.")
            else:
                st.write("**Bill Uploaded:** No")
                
            col1, col2 = st.columns(2)
            with col1:
                with st.form(f"approve_form_{exp.id}"):
                    remarks_app = st.text_input("Remarks (optional)", key=f"rem_a_{exp.id}")
                    if st.form_submit_button("Approve", type="primary"):
                        process_approval(db, exp, ExpenseStatus.APPROVED, remarks_app)
                        st.toast(f"Expense approved successfully!", icon="✅")
                        st.rerun()
            with col2:
                with st.form(f"reject_form_{exp.id}"):
                    remarks_rej = st.text_input("Remarks (Required for rejection)", key=f"rem_r_{exp.id}")
                    if st.form_submit_button("Reject"):
                        if not remarks_rej:
                            st.error("Please provide a reason for rejection.")
                        else:
                            process_approval(db, exp, ExpenseStatus.REJECTED, remarks_rej)
                            st.toast(f"Expense rejected successfully!", icon="❌")
                            st.rerun()

def process_approval(db, expense: Expense, new_status: ExpenseStatus, remarks: str):
    expense.status = new_status
    
    new_approval = Approval(
        expense_id=expense.id,
        approved_by=st.session_state.user_id,
        status=new_status if isinstance(new_status, str) else new_status.value,
        remarks=remarks
    )
    db.add(new_approval)
    
    # Audit Log
    from database.models import AuditLog
    db.add(AuditLog(
        user_id=st.session_state.user_id, 
        action="APPROVE" if new_status == ExpenseStatus.APPROVED else "REJECT", 
        entity="EXPENSE", 
        entity_id=expense.id
    ))
    
    db.commit()
