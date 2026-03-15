import streamlit as st
import bcrypt
from database.models import User
import extra_streamlit_components as stc

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def login_user(db, email, password):
    user = db.query(User).filter(User.email == email).first()
    if user and check_password(password, user.password_hash):
        if user.status != "active":
            return False, "User account is inactive."
        return True, user
    return False, "Invalid email or password."

def get_manager():
    if "cookie_manager" not in st.session_state:
        st.session_state.cookie_manager = stc.CookieManager(key="cookie_manager_init")
    return st.session_state.cookie_manager

def init_auth_state(db=None):
    cookie_manager = get_manager()
    
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "user_name" not in st.session_state:
        st.session_state.user_name = None
    if "role" not in st.session_state:
        st.session_state.role = None
    if "department_id" not in st.session_state:
        st.session_state.department_id = None

    # Persistent Session Check
    if not st.session_state.authenticated and db:
        session_cookie = cookie_manager.get("expense_tracker_session")
        if session_cookie:
            # For simplicity, session_cookie stores the email. 
            # In production, this should be a secure hashed token.
            user = db.query(User).filter(User.email == session_cookie).first()
            if user and user.status == "active":
                st.session_state.authenticated = True
                st.session_state.user_id = user.id
                st.session_state.user_name = user.name
                st.session_state.role = user.role.role_name
                st.session_state.department_id = user.department_id
                # No need to rerun here, st.session_state is updated for the current pass

def logout():
    cookie_manager = get_manager()
    cookie_manager.delete("expense_tracker_session")
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.role = None
    st.session_state.department_id = None
    st.rerun()

def authenticate_ui(db):
    st.title("Expense Tracker")
    st.subheader("Login")
    cookie_manager = get_manager()
    
    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            success, result = login_user(db, email, password)
            if success:
                st.session_state.authenticated = True
                st.session_state.user_id = result.id
                st.session_state.user_name = result.name
                st.session_state.role = result.role.role_name
                st.session_state.department_id = result.department_id
                
                # Set persistence cookie (lasts 7 days)
                cookie_manager.set("expense_tracker_session", email, expires_at=None)
                
                # Setup AuditLog for login action
                from database.models import AuditLog
                db.add(AuditLog(user_id=result.id, action="LOGIN", entity="USER", entity_id=result.id))
                db.commit()
                
                st.toast("Logged in successfully!", icon="🔓")
                st.rerun()
            else:
                st.error(result)
