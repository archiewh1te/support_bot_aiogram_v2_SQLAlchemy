from typing import Optional

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from database.models.base import TimedBaseModel


class Shops(TimedBaseModel):
    __tablename__ = 'shops'
    shop_id: Mapped[int] = mapped_column(BigInteger, autoincrement=False, primary_key=True)
    name_shop: Mapped[Optional[str]] = mapped_column(String(100))
    data_shop: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(String(150))
