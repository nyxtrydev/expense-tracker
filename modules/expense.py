import streamlit as st
import datetime
from services.expense_service import submit_expense, get_expenses_for_user
import pandas as pd

def expense_ui(db):
    st.title("My Expenses")
    
    tab1, tab2 = st.tabs(["Submit New Expense", "Expense History"])
    
    with tab1:
        st.subheader("Submit Expense")
        with st.form("expense_form", clear_on_submit=True):
            title = st.text_input("Expense Title", max_chars=100)
            category = st.selectbox("Category", ["Travel", "Meals", "Office Supplies", "Software", "Other"])
            amount = st.number_input("Amount (₹)", min_value=0.01, step=1.0)
            date = st.date_input("Date incurred", datetime.date.today())
            description = st.text_area("Description")
            
            uploaded_file = st.file_uploader("Upload Bill/Receipt (PDF, JPG, PNG)", type=['pdf', 'jpg', 'jpeg', 'png'])
            
            submitted = st.form_submit_button("Submit Expense")
            
            if submitted:
                if not title or amount <= 0:
                    st.error("Please provide a valid title and amount.")
                else:
                    # Convert date to datetime
                    expense_dt = datetime.datetime.combine(date, datetime.datetime.min.time())
                    
                    original_name = None
                    mime_type = None
                    if uploaded_file:
                        original_name = uploaded_file.name
                        mime_type = uploaded_file.type
                        
                    new_exp = submit_expense(
                        db=db,
                        user_id=st.session_state.user_id,
                        title=title,
                        amount=amount,
                        category=category,
                        description=description,
                        expense_date=expense_dt,
                        uploaded_file_obj=uploaded_file,
                        original_file_name=original_name,
                        mime_type=mime_type
                    )
                    
                    # Audit Log
                    from database.models import AuditLog
                    db.add(AuditLog(user_id=st.session_state.user_id, action="CREATE", entity="EXPENSE", entity_id=new_exp.id))
                    db.commit()
                    
                    st.toast("Expense submitted successfully!", icon="✅")
                    # No rerun here as it's a tabbed interface, but toast is better
                    
    with tab2:
        st.subheader("My Expense History")
        my_expenses = get_expenses_for_user(db, st.session_state.user_id)
        if my_expenses:
            data = []
            for e in my_expenses:
                data.append({
                    "Date": e.expense_date.strftime("%Y-%m-%d"),
                    "Title": e.title,
                    "Category": e.category,
                    "Amount": f"₹{e.amount:.2f}",
                    "Status": e.status.capitalize(),
                    "Has Bill": "Yes" if e.bill_path else "No",
                    "Bill Path": e.bill_path
                })
            
            df = pd.DataFrame(data)
            
            # Since Streamlit dataframe natively cannot put buttons in rows easily, we'll draw a simplified table + download options
            st.dataframe(df.drop(columns=["Bill Path"]) if not df.empty else df, use_container_width=True)
            
            st.write("---")
            st.subheader("Download My Bills")
            expenses_with_bills = [e for e in my_expenses if e.bill_path]
            if expenses_with_bills:
                for e in expenses_with_bills:
                    if e.bill_path.startswith("http"):
                        st.link_button(f"View / Download Bill for '{e.title}' ({e.expense_date.strftime('%Y-%m-%d')}) (Supabase)", e.bill_path)
                    else:
                        import os
                        if os.path.exists(e.bill_path):
                            with open(e.bill_path, "rb") as file:
                                st.download_button(
                                    label=f"Download Bill for '{e.title}' ({e.expense_date.strftime('%Y-%m-%d')})",
                                    data=file,
                                    file_name=os.path.basename(e.bill_path),
                                    mime="application/octet-stream",
                                    key=f"dl_my_bill_{e.id}"
                                )
            else:
                st.info("No bills available to download.")
        else:
            st.info("You haven't submitted any expenses yet.")
