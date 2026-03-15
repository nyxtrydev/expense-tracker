from database.db import engine, SessionLocal
from database.models import Base, User, Role, Department
import bcrypt
import os

MARKER_FILE = "init_success.txt"
if os.path.exists(MARKER_FILE):
    os.remove(MARKER_FILE)

try:
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    if not db.query(Role).first():
        roles = ["Super Admin", "Finance Admin", "Manager", "Employee", "Auditor"]
        for r in roles:
            db.add(Role(role_name=r))
        db.commit()
    
    if not db.query(Department).first():
        db.add(Department(name="IT", budget_limit=10000.0))
        db.add(Department(name="HR", budget_limit=5000.0))
        db.commit()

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
    with open(MARKER_FILE, "w") as f:
        f.write("SUCCESS")
    print("DONE")
except Exception as e:
    with open("init_error.txt", "w") as f:
        f.write(str(e))
    print(f"ERROR: {e}")
