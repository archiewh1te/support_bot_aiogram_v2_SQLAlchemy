from typing import Optional

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import TimedBaseModel


class User(TimedBaseModel):
    __tablename__ = 'registrations'
    user_id: Mapped[int] = mapped_column(BigInteger, autoincrement=False, primary_key=True)
    tg_first_name: Mapped[Optional[str]] = mapped_column(String(64))
    tg_last_name: Mapped[Optional[str]] = mapped_column(String(64))
    famils: Mapped[Optional[str]] = mapped_column(String(32))
    username: Mapped[Optional[str]] = mapped_column(String(20))
    phone: Mapped[Optional[int]] = mapped_column(String(20))
    magazin: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[Optional[str]] = mapped_column(String(25))
    access: Mapped[Optional[str]] = mapped_column(BigInteger)
    reason: Mapped[Optional[str]] = mapped_column(String(100))


