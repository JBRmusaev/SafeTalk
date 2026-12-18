from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime, timezone, timedelta

MSK = timezone(timedelta(hours=3))

def get_msk_time():
    return datetime.now(MSK).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


# Таблица users
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True, nullable=False)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=get_msk_time)




