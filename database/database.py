from datetime import datetime, timezone
from typing import Optional

import sqlite3
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, sessionmaker


DB_PATH = "text-history.db"

Test_DB_PATH = "text-history.db"

engine = create_engine(f"sqlite:///{Test_DB_PATH}", echo=True)


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False) 

from .models import User, History

with engine.connect() as conn:
    result = conn.execute(text("select 'hello world'"))
    print(result.all())


def create_database():

    Base.metadata.create_all(bind= engine)


def add_history(raw_text: str, word_count: int, character_count: int, user: str):

    with SessionLocal() as session:
        history =History(
            created_at=datetime.now(timezone.utc),
            raw_text = raw_text,
            word_count = word_count,
            character_count = character_count,
            username = user
        )

        session.add(history)
        session.commit()

def get_history(user:str):

    
    with SessionLocal() as session:
        statement = (
            select(History)
            .where(History.username ==user)
            .order_by(History.id.desc())
            .limit(50)
        )
        return session.scalars(statement).all()

def get_user(username: str):
    with SessionLocal() as session:
        statement = select(User).where(
            User.username == username
        )
        return session.scalar(statement)


def create_user(username: str, hashed_password: str, full_name: str = "", token_version: int = 0):
    with SessionLocal() as session:

        try:
            user = User(
                username = username,
                hashed_password = hashed_password,
                full_name = full_name,
                token_version = token_version
            )
            session.add(user)
            session.commit()
            return True
        except IntegrityError:
            session.rollback()
            return False


def increment_token_version(username: str):
    with SessionLocal() as session:
        user = session.get(User, username)

        if user is None:
            return False

        
        user.token_version += 1
        session.commit()
        return True
