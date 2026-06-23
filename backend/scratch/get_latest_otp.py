import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.config import DATABASE_URL
from database.models import Otp

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    otp_record = db.query(Otp).filter(Otp.email == "vrajdonga81@gmail.com").order_by(Otp.created_at.desc()).first()
    if otp_record:
        print(otp_record.otp_code)
    else:
        print("NONE")
finally:
    db.close()
