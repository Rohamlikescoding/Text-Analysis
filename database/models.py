from datetime import datetime

from sqlalchemy import DateTime, String, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String, primary_key=True
    )
    hashed_password: Mapped[str] = mapped_column(
        String, nullable=False
    )
    full_name: Mapped[str|None] = mapped_column(
        String, nullable= True
    )
    token_version: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    # relations:
    history: Mapped[list["History"]] = relationship(
        back_populates="user"
    )

class History(Base):
    __tablename__ = "history"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement= True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable= False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False)
    character_count: Mapped[int] = mapped_column(Integer, nullable=False)

    username: Mapped[str] = mapped_column(
        ForeignKey("users.username"),
        nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="history")
