""" Setting configs for the bot from environment variables """

import logging
from dataclasses import dataclass
from urllib.parse import quote

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError
from aiogram.methods.base import TelegramMethod, TelegramType
from environs import Env
from sqlalchemy import URL

logger = logging.getLogger(__name__)

# getUpdates уже пишет dispatcher; sendChatAction глотается в SafeChatActionSender
_SKIP_NETWORK_LOG = frozenset({"getUpdates", "sendChatAction"})


class TelegramSession(AiohttpSession):
    """Логирует method Bot API при таймауте/обрыве, иначе в логе только «Request timeout error»."""

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,
    ) -> TelegramType:
        try:
            return await super().make_request(bot, method, timeout)
        except TelegramNetworkError as err:
            api_method = method.__api_method__
            if api_method not in _SKIP_NETWORK_LOG:
                logger.warning(
                    "Telegram сеть method=%s chat_id=%s: %s",
                    api_method,
                    getattr(method, "chat_id", None),
                    err.message,
                )
            raise


@dataclass(slots=True, frozen=True)
class DbConfig:
    """Postgres database config"""

    host: str
    """ Host """
    port: int
    """ Port """
    password: str
    """ User password """
    user: str
    """ User name """
    database: str
    """ Database name """
    are_groups_collected: bool
    """
    If false, then groups will be collected for the search function by group name

    **Need to set to True after the first run in ./../.env**
    """

    @property
    def connection_url(self) -> URL:
        """PostgreSQL connection parameters for the bot and Alembic."""
        return URL.create(
            "postgresql+asyncpg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.database,
        )


@dataclass(slots=True, frozen=True)
class RedisConfig:
    """Redis data store config"""

    host: str
    """ Host """
    port: int
    """ Port """
    password: str
    """ Password """

    @property
    def connection_url(self) -> str:
        """
        Redis data store url
        :return: url for connecting to the storage without db
        """
        redis_url = f"redis://:{self.password}@{self.host}:{self.port}"
        return redis_url


@dataclass(slots=True, frozen=True)
class TgBot:
    """Telegram bot config"""

    token: str
    """ The token for bot from BotFather """
    admin_ids: list[int]
    """ Telegram admin IDs """


@dataclass(slots=True, frozen=True)
class Proxy:
    """Proxy config"""

    login: str
    """ Login for proxies """
    password: str
    """ Password for proxies """
    ips: list[str]
    """ List of IP addresses for proxies """

    def url(self, ip: str) -> str:
        """Build an HTTP proxy URL, including credentials with reserved characters."""
        return f"http://{quote(self.login, safe='')}:{quote(self.password, safe='')}@{ip}"


@dataclass(slots=True, frozen=True)
class Config:
    """Combining config for the program"""

    tg_bot: TgBot
    """ Telegram bot config """
    database: DbConfig
    """ Postgres database config """
    redis: RedisConfig
    """ Redis data store config """
    proxy: Proxy
    """ Proxy config """


def load_config(path: str = None) -> Config:
    """Loading and installing configs from environment variables
    :param path: path to .env
    :return: Config object
    """
    env = Env()
    env.read_env(path)

    return Config(
        tg_bot=TgBot(token=env.str("BOT_TOKEN"), admin_ids=list(map(int, env.list("ADMINS")))),
        database=DbConfig(
            host=env.str("DB_HOST"),
            port=env.int("DB_PORT"),
            password=env.str("DB_PASS"),
            user=env.str("DB_USER"),
            database=env.str("DB_NAME"),
            are_groups_collected=env.bool("ARE_GROUPS_COLLECTED"),
        ),
        redis=RedisConfig(
            host=env.str("REDIS_HOST"),
            port=env.int("REDIS_PORT"),
            password=env.str("REDIS_PASSWORD"),
        ),
        proxy=Proxy(
            login=env.str("PROXY_LOGIN"),
            password=env.str("PROXY_PASSWORD"),
            ips=list(map(str, env.list("PROXY_IPS"))),
        ),
    )


app_config = load_config(".env")
bot = Bot(
    token=app_config.tg_bot.token,
    session=TelegramSession(),
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
