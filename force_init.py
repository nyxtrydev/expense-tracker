from database.db import engine, SessionLocal
from database.models import Base, User, Role, Department
import bcrypt
import os

print("Force initializing database...")
try:
    # Create all tables
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

    # Seed
    db = SessionLocal()
    
    # Roles
    if not db.query(Role).first():
        print("Seeding Roles...")
        roles = ["Super Admin", "Finance Admin", "Manager", "Employee", "Auditor"]
        for r in roles:
            db.add(Role(role_name=r))
        db.commit()
    
    # Departments
    if not db.query(Department).first():
        print("Seeding Departments...")
        db.add(Department(name="IT", budget_limit=10000.0))
        db.add(Department(name="HR", budget_limit=5000.0))
        db.commit()

    # Super Admin
    sa_role = db.query(Role).filter(Role.role_name == "Super Admin").first()
    it_dept = db.query(Department).filter(Department.name == "IT").first()
    
    if not db.query(User).filter(User.email == "admin@expensetrack.er").first():
        print("Seeding Super Admin...")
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
        print("Super Admin created.")
    else:
        print("Super Admin already exists.")
    
    db.close()
    print("INITIALIZATION_COMPLETE")
except Exception as e:
    print(f"Error during initialization: {e}")
