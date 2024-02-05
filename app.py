from data.config import load_config, Config
from database.function.setup import create_engine, sync_database_tables, create_session_pool
from loader import bot
from middlewares import ThrottlingMiddleware, ConfigMiddleware, DatabaseMiddleware
from aiogram import Dispatcher

config = load_config('.env')


def register_global_middlewares(dp: Dispatcher, config: Config, session_pool):
    """ Function to register global middlewares for the bot. """
    dp.middleware.setup(ConfigMiddleware(config))
    dp.middleware.setup(DatabaseMiddleware(session_pool))


async def on_startup(dp):
    engine = create_engine(db=config.db, echo=True)
    await sync_database_tables(engine=engine, drop_tables=False)
    session_pool = create_session_pool(engine=engine)

    bot.config = config
    bot.db = session_pool

    register_global_middlewares(dp=dp, config=config, session_pool=session_pool)
    dp.middleware.setup(ThrottlingMiddleware())

    from utils.notify_admins import on_startup_notify
    await on_startup_notify(dp)

    from utils.set_bot_commands import set_default_commands
    await set_default_commands(dp)


if __name__ == '__main__':
    from aiogram import executor, Dispatcher
    from handlers import dp

    executor.start_polling(dp, on_startup=on_startup)
