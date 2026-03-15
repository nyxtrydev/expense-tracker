import streamlit as st
import pandas as pd
from database.models import Expense, User, Department, Budget, ExpenseStatus
from sqlalchemy import func

def reports_ui(db):
    st.title("Reports")
    
    if st.session_state.role not in ["Super Admin", "Finance Admin"]:
        st.error("You do not have permission to view reports.")
        return
        
    tab1, tab2, tab3 = st.tabs(["Monthly Spend", "Department Variance", "User Expense History"])
    
    with tab1:
        st.subheader("Monthly Spend (Approved Expenses)")
        
        # Group by month
        # Note: SQLite month extraction varies, this handles general aggregation in Python for simplicity
        expenses = db.query(Expense).filter(Expense.status == ExpenseStatus.APPROVED).all()
        if expenses:
            data = []
            for e in expenses:
                data.append({
                    "Date": e.expense_date,
                    "Amount": e.amount
                })
            df = pd.DataFrame(data)
            df['Month'] = df['Date'].dt.to_period('M').astype(str)
            monthly_totals = df.groupby('Month')['Amount'].sum().reset_index()
            
            st.bar_chart(monthly_totals, x="Month", y="Amount")
            st.dataframe(monthly_totals.rename(columns={"Amount": "Total Spend (₹)"}), use_container_width=True)
        else:
            st.info("No approved expense data available for charts.")
            
    with tab2:
        st.subheader("Department Variance")
        departments = db.query(Department).all()
        data = []
        for d in departments:
            spend = db.query(func.sum(Expense.amount)).join(User).filter(
                User.department_id == d.id, 
                Expense.status == ExpenseStatus.APPROVED
            ).scalar() or 0.0
            variance = d.budget_limit - float(spend)
            
            data.append({
                "Department": d.name,
                "Allocated Budget": f"₹{d.budget_limit:.2f}",
                "Actual Spend": f"₹{spend:.2f}",
                "Variance": f"₹{variance:.2f}"
            })
        st.table(pd.DataFrame(data))
        
    with tab3:
        st.subheader("User Expense Search")
        users = db.query(User).all()
        user_opt = {u.name: u.id for u in users}
        
        selected_user = st.selectbox("Select User", options=list(user_opt.keys()))
        
        if selected_user:
            user_id = user_opt[selected_user]
            user_exp = db.query(Expense).filter(Expense.user_id == user_id).order_by(Expense.expense_date.desc()).all()
            
            if user_exp:
                usr_data = []
                for e in user_exp:
                    usr_data.append({
                        "Date": e.expense_date.strftime("%Y-%m-%d"),
                        "Title": e.title,
                        "Category": e.category,
                        "Amount": f"₹{e.amount:.2f}",
                        "Status": e.status.capitalize() if isinstance(e.status, str) else e.status.value.capitalize(),
                    })
                df = pd.DataFrame(usr_data)
                st.dataframe(df, use_container_width=True)
                
                # Download User Bills
                st.write("---")
                expenses_with_bills = [e for e in user_exp if e.bill_path]
                if expenses_with_bills:
                    st.subheader(f"Download Bills for {selected_user}")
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
                                        key=f"dl_rep_bill_{e.id}"
                                    )
                
                st.write("---")
                
                # Download PDF
                from fpdf import FPDF
                
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Helvetica", size=14)
                pdf.cell(200, 10, txt=f"Expense Report: {selected_user}", ln=1, align='C')
                pdf.ln(5)
                
                pdf.set_font("Helvetica", style="B", size=10)
                pdf.cell(30, 10, "Date", border=1)
                pdf.cell(70, 10, "Title", border=1)
                pdf.cell(40, 10, "Category", border=1)
                pdf.cell(25, 10, "Amount", border=1)
                pdf.cell(25, 10, "Status", border=1)
                pdf.ln()
                
                pdf.set_font("Helvetica", size=9)
                for item in usr_data:
                    pdf.cell(30, 10, item['Date'], border=1)
                    title = item['Title'][:35].replace('\n', ' ').replace('\r', '')
                    pdf.cell(70, 10, title.encode('latin1', 'replace').decode('latin1'), border=1)
                    pdf.cell(40, 10, item['Category'], border=1)
                    amt = item['Amount'].replace('₹', 'Rs ')  # Font compat
                    pdf.cell(25, 10, amt.encode('latin1', 'replace').decode('latin1'), border=1)
                    pdf.cell(25, 10, item['Status'], border=1)
                    pdf.ln()
                    
                pdf_bytes = bytes(pdf.output())
                
                st.download_button(
                    label="Download Report as PDF",
                    data=pdf_bytes,
                    file_name=f"{selected_user}_expense_report.pdf",
                    mime="application/pdf",
                )
            else:
                st.info("No expenses found for this user.")
