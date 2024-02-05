from sqlalchemy import delete, select, update, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.shops import Shops


async def create_shops(
        session: AsyncSession, shop_id: int, name_shop: str, data_shop: str, description: str, commit: bool = False
) -> Shops | None:
    """ This function adds a new shop to the database """
    stmt = insert(
        Shops
    ).values(
        shop_id=shop_id,
        name_shop=name_shop,
        data_shop=data_shop,
        description=description
    ).on_conflict_do_nothing().returning(Shops)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def count_shops(session: AsyncSession):
    """ This function gets count applications from the database """
    stmt = func.count(Shops.shop_id)
    result = await session.execute(stmt)
    count = result.scalars().first()
    return count


async def select_all_shop(session: AsyncSession):
    """ This function gets all shops from the database """
    query = select(Shops)
    result = await session.execute(query)
    shop = result.scalars().all()
    return shop


async def select_shops(session: AsyncSession, data_shop: str) -> Shops | None:
    """ This function gets shop for the given data_shop from the database """
    stmt = select(Shops).where(Shops.data_shop == data_shop)
    result = await session.execute(stmt)
    return result.scalars().first()


async def select_shops_id(session: AsyncSession, shop_id: int) -> Shops | None:
    """ This function gets shop for the given shop_id from the database """
    stmt = select(Shops).where(Shops.shop_id == shop_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def delete_shop(session: AsyncSession, shop_id: int, commit: bool = False):
    """ This function removes the user from the database """
    stmt = delete(Shops).where(Shops.shop_id == shop_id)
    await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()


async def update_name_shop(session: AsyncSession, shop_id: int, name_shop: str, commit: bool = False) -> Shops | None:
    """ This function changes the name shop of the shop in the database """
    stmt = update(
        Shops
    ).where(
        Shops.shop_id == shop_id
    ).values(
        name_shop=name_shop
    ).returning(Shops)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_prefix_shop(session: AsyncSession, shop_id: int, data_shop: str, commit: bool = False) -> Shops | None:
    """ This function changes the prefix of the shop in the database """
    stmt = update(
        Shops
    ).where(
        Shops.shop_id == shop_id
    ).values(
        data_shop=data_shop
    ).returning(Shops)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_desc_shop(session: AsyncSession, shop_id: int, description: str, commit: bool = False) -> Shops | None:
    """ This function changes the description of the shop in the database """
    stmt = update(
        Shops
    ).where(
        Shops.shop_id == shop_id
    ).values(
        description=description
    ).returning(Shops)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()
