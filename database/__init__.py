import sqlite3
from pathlib import Path

from config import Config


def get_connection(database=True):
    driver = Config.DB_DRIVER.lower()

    if driver == "sqlite":
        db_path = Path(Config.SQLITE_DATABASE)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        return connection

    if driver != "mysql":
        raise RuntimeError(f"Driver de banco nao suportado: {Config.DB_DRIVER}")

    try:
        import mysql.connector
        from mysql.connector import Error
    except ImportError as exc:
        raise RuntimeError(
            "mysql-connector-python nao esta instalado. "
            "Instale a dependencia ou use DB_DRIVER=sqlite."
        ) from exc

    config = {
        "host": Config.MYSQL_HOST,
        "user": Config.MYSQL_USER,
        "password": Config.MYSQL_PASSWORD,
        "port": Config.MYSQL_PORT,
    }

    if database:
        config["database"] = Config.MYSQL_DATABASE

    try:
        return mysql.connector.connect(**config)
    except Error as exc:
        raise RuntimeError(f"Erro ao conectar ao banco de dados: {exc}") from exc


def _prepare_query(query):
    if Config.DB_DRIVER.lower() == "sqlite":
        return query.replace("%s", "?")

    return query


def fetch_all(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True) if Config.DB_DRIVER.lower() == "mysql" else connection.cursor()
    cursor.execute(_prepare_query(query), params or ())
    rows = cursor.fetchall()
    results = [dict(row) for row in rows] if Config.DB_DRIVER.lower() == "sqlite" else rows
    cursor.close()
    connection.close()
    return results


def fetch_one(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True) if Config.DB_DRIVER.lower() == "mysql" else connection.cursor()
    cursor.execute(_prepare_query(query), params or ())
    row = cursor.fetchone()
    result = dict(row) if row and Config.DB_DRIVER.lower() == "sqlite" else row
    cursor.close()
    connection.close()
    return result


def execute(query, params=None):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(_prepare_query(query), params or ())
    connection.commit()
    last_id = cursor.lastrowid
    cursor.close()
    connection.close()
    return last_id


def init_database():
    if Config.DB_DRIVER.lower() != "sqlite":
        return

    schema_path = Path(__file__).with_name("sqlite_schema.sql")
    connection = get_connection()
    with schema_path.open("r", encoding="utf-8") as schema_file:
        connection.executescript(schema_file.read())
    _migrate_sqlite_funcionarios(connection)
    _migrate_sqlite_refeicoes(connection)
    connection.close()


def _migrate_sqlite_funcionarios(connection):
    columns = connection.execute("PRAGMA table_info(funcionarios)").fetchall()
    column_names = {column["name"] for column in columns}

    if "matricula" not in column_names:
        return

    connection.executescript(
        """
        PRAGMA foreign_keys=off;

        CREATE TABLE funcionarios_novo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            setor TEXT NOT NULL,
            ativo INTEGER NOT NULL DEFAULT 1,
            criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        INSERT INTO funcionarios_novo (id, nome, setor, ativo, criado_em)
        SELECT id, nome, setor, ativo, criado_em
          FROM funcionarios;

        DROP TABLE funcionarios;
        ALTER TABLE funcionarios_novo RENAME TO funcionarios;

        PRAGMA foreign_keys=on;
        """
    )
    connection.commit()


def _migrate_sqlite_refeicoes(connection):
    columns = connection.execute("PRAGMA table_info(refeicoes)").fetchall()
    column_names = {column["name"] for column in columns}

    migrations = {
        "fornecedor_id": "ALTER TABLE refeicoes ADD COLUMN fornecedor_id INTEGER",
        "numero_nota": "ALTER TABLE refeicoes ADD COLUMN numero_nota TEXT",
        "quantidade": "ALTER TABLE refeicoes ADD COLUMN quantidade INTEGER NOT NULL DEFAULT 1",
        "valor_unitario": "ALTER TABLE refeicoes ADD COLUMN valor_unitario REAL NOT NULL DEFAULT 0.00",
        "valor_extra": "ALTER TABLE refeicoes ADD COLUMN valor_extra REAL NOT NULL DEFAULT 0.00",
        "valor_total": "ALTER TABLE refeicoes ADD COLUMN valor_total REAL NOT NULL DEFAULT 0.00",
    }

    for column_name, statement in migrations.items():
        if column_name not in column_names:
            connection.execute(statement)

    connection.execute(
        """
        UPDATE refeicoes
           SET valor_total = CASE WHEN valor_total = 0 THEN valor ELSE valor_total END,
               valor_unitario = CASE WHEN valor_unitario = 0 THEN valor ELSE valor_unitario END
        """
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_refeicoes_nota ON refeicoes(numero_nota)")
    connection.commit()
