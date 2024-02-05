from typing import Optional

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import TimedBaseModel


class Application(TimedBaseModel):
    __tablename__ = 'Applications'
    app_id: Mapped[int] = mapped_column(BigInteger, autoincrement=False, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[Optional[str]] = mapped_column(String(64))
    tg_first_name: Mapped[Optional[str]] = mapped_column(String(64))
    tg_last_name: Mapped[Optional[str]] = mapped_column(String(64))
    famils: Mapped[Optional[str]] = mapped_column(String(100))
    username: Mapped[Optional[int]] = mapped_column(String(100))
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    magazin: Mapped[Optional[str]] = mapped_column(String(100))
    text_app: Mapped[Optional[str]] = mapped_column(String(1000))
    time_create_app: Mapped[Optional[str]] = mapped_column(String(64))
    reply_text_admin: Mapped[Optional[str]] = mapped_column(String(1000))
    by_admin: Mapped[int] = mapped_column(BigInteger)


