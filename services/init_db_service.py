from database.db import engine, SessionLocal
from database.models import Base, User, Role, Department
import bcrypt
import streamlit as st

def ensure_db_initialized():
    """
    Checks if the database is initialized. If not, creates tables and seeds default data.
    """
    try:
        # Create tables if they don't exist
        Base.metadata.create_all(bind=engine)
        
        db = SessionLocal()
        
        # Seed Roles if missing
        if not db.query(Role).first():
            roles = ["Super Admin", "Finance Admin", "Manager", "Employee", "Auditor"]
            for r in roles:
                db.add(Role(role_name=r))
            db.commit()
            
        # Seed Departments if missing
        if not db.query(Department).first():
            db.add(Department(name="IT", budget_limit=10000.0))
            db.add(Department(name="HR", budget_limit=5000.0))
            db.commit()

        # Seed Super Admin if missing
        sa_role = db.query(Role).filter(Role.role_name == "Super Admin").first()
        it_dept = db.query(Department).filter(Department.name == "IT").first()
        
        if not db.query(User).filter(User.email == "admin@expensetrack.er").first():
            pwd_hash = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            admin = User(
                name="System Admin",
                email="admin@expensetrack.er",
                role_id=sa_role.id,
                department_id=it_dept.id,
                password_hash=pwd_hash
            )
            db.add(admin)
            db.commit()
            
        db.close()
    except Exception as e:
        st.error(f"Database Initialization Error: {e}")
        st.stop()
