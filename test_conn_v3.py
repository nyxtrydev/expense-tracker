import os
import socket
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("DATABASE_URL")
if not url:
    print("No DATABASE_URL found in .env")
    exit()

print(f"Verifying host connectivity...")
# Basic DNS check
try:
    host = url.split("@")[1].split(":")[0]
    print(f"Resolving host: {host}")
    addr = socket.gethostbyname(host)
    print(f"Host IP: {addr}")
except Exception as e:
    print(f"Host resolution failed: {e}")

print("Testing SQLAlchemy connection (10s timeout)...")
try:
    # Remove escaped percents for direct test
    clean_url = url.replace("%%", "%")
    engine = create_engine(clean_url, connect_args={"connect_timeout": 10})
    with engine.connect() as conn:
        print("SUCCESS: Database is reachable!")
except Exception as e:
    print(f"FAILURE: {e}")
