from sqlalchemy import delete, select, update, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from database.models.applications import Application


async def add_app(
        session: AsyncSession, app_id: int, user_id: int, tg_first_name: str, tg_last_name: str, famils: str,
        username: str, phone: int, status: str,
        magazin: str, text_app: str, reply_text_admin: str, by_admin: int, time_create_app: str, commit: bool = False
) -> Application | None:
    """ This function adds a new app to the database """
    stmt = insert(
        Application
    ).values(
        app_id=app_id, user_id=user_id, status=status, tg_first_name=tg_first_name, tg_last_name=tg_last_name,
        famils=famils,
        username=username, phone=phone, magazin=magazin, text_app=text_app, time_create_app=time_create_app,
        reply_text_admin=reply_text_admin, by_admin=by_admin
    ).on_conflict_do_nothing().returning(Application)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def delete_app(session: AsyncSession, app_id: int, commit: bool = False):
    """ This function removes the user from the database """
    stmt = delete(Application).where(Application.app_id == app_id)
    await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()


async def select_application(session: AsyncSession, app_id: int) -> Application | None:
    """ This function gets app from the database """
    stmt = select(Application).where(Application.app_id == app_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def count_applications(session: AsyncSession):
    """ This function gets count applications from the database """
    stmt = func.max(Application.app_id)
    result = await session.execute(stmt)
    count = result.scalars().first()
    return count


async def select_all_apps(session: AsyncSession):
    """ This function gets all apps from the database """
    sql = select(Application).order_by(Application.app_id)
    app_sql = await session.execute(sql)
    app = app_sql.scalars().all()
    return app


async def update_reply_applications(session: AsyncSession, app_id: int, reply_text_admin: str, by_admin: int,
                                    commit: bool = False) -> Application | None:
    """ This function changes the reply_text_admin, by_admin in the database """
    stmt = update(
        Application
    ).where(
        Application.app_id == app_id
    ).values(
        reply_text_admin=reply_text_admin,
        by_admin=by_admin
    ).returning(Application)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()


async def update_status_applications(session: AsyncSession, app_id: int, status: str,
                                     commit: bool = False) -> Application | None:
    """ This function changes the reply_text_admin, by_admin in the database """
    stmt = update(
        Application
    ).where(
        Application.app_id == app_id
    ).values(
        status=status
    ).returning(Application)
    result = await session.execute(stmt)

    if commit:
        await session.commit()
    else:
        await session.flush()

    return result.scalars().first()
