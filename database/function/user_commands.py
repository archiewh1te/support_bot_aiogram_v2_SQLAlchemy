from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.users import User


async def create_user(
        session: AsyncSession, user_id: int, tg_first_name: str, tg_last_name: str, famils: str, username: str,
        phone: int,
        magazin: str, status: str, access: int, reason: str, commit: bool = False
) -> User | None:
    """ This function adds a new user to the database """
    stmt = insert(
        User
    ).values(
        user_id=user_id, tg_first_name=tg_first_name, tg_last_name=tg_last_name,
        famils=famils, username=username, phone=phone, magazin=magazin, status=status,
        access=access, reason=reason
    ).on_conflict_do_nothing().returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def delete_user(session: AsyncSession, user_id: int, commit: bool = False):
    """ This function removes the user from the database """
    stmt = delete(User).where(User.user_id == user_id)
    await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()


async def select_user(session: AsyncSession, user_id: int) -> User | None:
    """ This function gets user from the database """
    stmt = select(User).where(User.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def select_user_filter(session: AsyncSession, user_id: int, status: str) -> User | None:
    """ This function gets user filter from the database """
    stmt = select(User).where(User.user_id == user_id, User.status == status)
    result = await session.execute(stmt)
    return result.scalars().first()


async def select_username(session: AsyncSession, username: str) -> User | None:
    """ This function gets username from the database """
    stmt = select(User).where(User.username == username)
    result = await session.execute(stmt)
    return result.scalars().first()


async def select_shop(session: AsyncSession, magazin: str):
    """ This function gets all users for the given magazin from the database """
    stmt = select(User).where(User.magazin == magazin)
    result = await session.execute(stmt)
    return result.scalars().all()


async def select_all_users(session: AsyncSession):
    """ This function gets all users from the database """
    query = select(User)
    result = await session.execute(query)
    users = result.scalars().all()
    return users


async def update_username(session: AsyncSession, user_id: int, username: str, commit: bool = False) -> User | None:
    """ This function changes the language of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        username=username
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_access(session: AsyncSession, user_id: int, access: int, commit: bool = False) -> User | None:
    """ This function changes the access of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        access=access
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_status_reason(session: AsyncSession, user_id: int, status: str, reason: str,
                               commit: bool = False) -> User | None:
    """ This function changes the status and reason of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        status=status,
        reason=reason
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_shop(session: AsyncSession, user_id: int, magazin: str, commit: bool = False) -> User | None:
    """ This function changes the shop of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        magazin=magazin
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_famils(session: AsyncSession, user_id: int, famils: str, commit: bool = False) -> User | None:
    """ This function changes the famils of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        famils=famils
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_phone(session: AsyncSession, user_id: int, phone: int, commit: bool = False) -> User | None:
    """ This function changes the shop of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        phone=phone
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_status_blocked(session: AsyncSession, user_id: int, status: str, reason: str,
                                commit: bool = False) -> User | None:
    """ This function changes the status and reason by blocked of the user in the database """
    stmt = update(
        User
    ).where(
        User.user_id == user_id
    ).values(
        status=status,
        reason=reason
    ).returning(User)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()
