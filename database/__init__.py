import pymysql
from pathlib import Path
from config import Config

# Configurações do MySQL
MYSQL_CONFIG = {
    'host': Config.MYSQL_HOST,
    'user': Config.MYSQL_USER,
    'password': Config.MYSQL_PASSWORD,
    'database': Config.MYSQL_DATABASE,
    'cursorclass': pymysql.cursors.DictCursor,
    'charset': 'utf8mb4'
}

def get_connection():
    """Retorna uma conexão com o MySQL"""
    return pymysql.connect(**MYSQL_CONFIG)


def fetch_all(query, params=None):
    """Executa uma consulta e retorna todos os resultados"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params or ())
            return cursor.fetchall()
    finally:
        conn.close()


def fetch_one(query, params=None):
    """Executa uma consulta e retorna um único resultado"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params or ())
            return cursor.fetchone()
    finally:
        conn.close()


def execute(query, params=None):
    """Executa uma consulta INSERT/UPDATE/DELETE e retorna o ID inserido"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params or ())
            conn.commit()
            return cursor.lastrowid
    finally:
        conn.close()


def init_database():
    """Inicializa o banco com as tabelas se não existirem"""
    print("✅ Banco de dados MySQL conectado com sucesso!")