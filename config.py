import os

from dotenv import load_dotenv

load_dotenv(override=True)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "troque-esta-chave")
    SESSION_TYPE = "filesystem"
    SESSION_PERMANENT = False
    LOGIN_USERNAME = os.getenv("USERNAME", "admin")
    LOGIN_PASSWORD = os.getenv("PASSWORD_SALT", "")

    DB_DRIVER = os.getenv("DB_DRIVER", "sqlite")
    SQLITE_DATABASE = os.getenv("SQLITE_DATABASE", "database/app.db")

    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "sistema_alimentacao_minasfalto")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
