import os
from database.db import SessionLocal, engine
from database.models import Role, User, Department, Base
import bcrypt

def seed_db():
    print("Beginning Database Seed...")
    db = SessionLocal()
    
    # Check roles
    if not db.query(Role).first():
        print("Seeding Roles...")
        roles = ["Super Admin", "Finance Admin", "Manager", "Employee", "Auditor"]
        for r in roles:
            db.add(Role(role_name=r))
        db.commit()
        
    # Check default department
    if not db.query(Department).first():
        print("Seeding default Department...")
        db.add(Department(name="IT", budget_limit=10000.0))
        db.add(Department(name="HR", budget_limit=5000.0))
        db.commit()

    # Check Super Admin
    sa_role = db.query(Role).filter(Role.role_name == "Super Admin").first()
    it_dept = db.query(Department).filter(Department.name == "IT").first()
    
    if not db.query(User).filter(User.email == "admin@expensetrack.er").first():
        print("Seeding Super Admin user...")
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
        print("Super Admin created. Login: admin@expensetrack.er / admin123")
    else:
        print("Super Admin already exists.")
        
    db.close()
    print("Seed complete.")

if __name__ == "__main__":
    seed_db()
