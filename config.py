import os
from dotenv import load_dotenv

load_dotenv(override=True)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "troque-esta-chave")
    SESSION_TYPE = "filesystem"
    SESSION_PERMANENT = False
    LOGIN_USERNAME = os.getenv("USERNAME", "admin")
    LOGIN_PASSWORD = os.getenv("PASSWORD_SALT", "")

    # SQLite (mantido para referência)
    SQLITE_DATABASE = os.getenv("SQLITE_DATABASE", "database/app.db")

    # MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_USER = os.getenv("MYSQL_USER", "minasfalto_alimentacao_app")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "Alimentacao_2026!")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "minasfalto_alimentacao")