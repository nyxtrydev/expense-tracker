import streamlit as st
import pandas as pd
import bcrypt
from database.models import User, Role, Department

def user_management_ui(db):
    st.title("User Management")
    
    if st.session_state.role not in ["Super Admin", "Finance Admin"]:
        st.error("You do not have permission to view this page.")
        return
        
    tab1, tab2 = st.tabs(["Create New User", "Existing Users"])
    
    with tab1:
        st.subheader("Add a New Platform User")
        roles = db.query(Role).all()
        departments = db.query(Department).all()
        
        role_map = {r.role_name: r.id for r in roles}
        dept_map = {d.name: d.id for d in departments}
        
        with st.form("create_user_form", clear_on_submit=True):
            name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input("Initial Password", type="password")
            role_name = st.selectbox("Assign Role", options=list(role_map.keys()))
            dept_name = st.selectbox("Assign Department", options=list(dept_map.keys()))
            
            submitted = st.form_submit_button("Create User")
            if submitted:
                if not name or not email or not password:
                    st.error("All fields (Name, Email, Password) are required.")
                else:
                    existing = db.query(User).filter(User.email == email).first()
                    if existing:
                        st.error("User with this email already exists.")
                    else:
                        pwd_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                        new_user = User(
                            name=name,
                            email=email,
                            role_id=role_map[role_name],
                            department_id=dept_map[dept_name],
                            password_hash=pwd_hash
                        )
                        db.add(new_user)
                        
                        # Audit Log
                        from database.models import AuditLog
                        db.commit()
                        db.refresh(new_user)
                        db.add(AuditLog(user_id=st.session_state.user_id, action="CREATE", entity="USER", entity_id=new_user.id))
                        db.commit()
                        
                        st.toast(f"User {name} ({role_name}) created successfully.", icon="👤")
                        
    with tab2:
        st.subheader("User Directory")
        users = db.query(User).all()
        data = []
        for u in users:
            dept_name = u.department.name if u.department else "N/A"
            role_n = u.role.role_name if u.role else "N/A"
            data.append({
                "ID": u.id,
                "Name": u.name,
                "Email": u.email,
                "Role": role_n,
                "Department": dept_name,
                "Status": u.status
            })
        st.dataframe(pd.DataFrame(data), use_container_width=True)
