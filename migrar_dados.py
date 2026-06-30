import sqlite3
import pymysql
from config import Config

print("=" * 60)
print("🔄 MIGRANDO DADOS DO SQLITE PARA O MYSQL")
print("=" * 60)

# 1. Conectar no SQLite
print("\n📂 Conectando ao SQLite...")
sqlite_conn = sqlite3.connect(Config.SQLITE_DATABASE)
sqlite_conn.row_factory = sqlite3.Row
sqlite_cursor = sqlite_conn.cursor()

# 2. Conectar no MySQL
print("📂 Conectando ao MySQL...")
mysql_conn = pymysql.connect(
    host=Config.MYSQL_HOST,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DATABASE,
    charset='utf8mb4'
)
mysql_cursor = mysql_conn.cursor()

# 3. Lista de tabelas para migrar
tabelas = ['funcionarios', 'fornecedores', 'refeicoes', 'custos']

total_migrado = 0

for tabela in tabelas:
    print(f"\n📋 Migrando {tabela}...")
    
    # Buscar dados do SQLite
    sqlite_cursor.execute(f"SELECT * FROM {tabela}")
    rows = sqlite_cursor.fetchall()
    
    if not rows:
        print(f"   ⚠️ Nenhum dado encontrado em {tabela}")
        continue
    
    # Pegar nomes das colunas
    columns = [desc[0] for desc in sqlite_cursor.description]
    placeholders = ', '.join(['%s'] * len(columns))
    columns_str = ', '.join(columns)
    
    # Inserir no MySQL
    inseridos = 0
    for row in rows:
        values = tuple(row[col] for col in columns)
        sql = f"INSERT INTO {tabela} ({columns_str}) VALUES ({placeholders})"
        try:
            mysql_cursor.execute(sql, values)
            inseridos += 1
        except Exception as e:
            print(f"   ❌ Erro ao inserir: {e}")
    
    mysql_conn.commit()
    print(f"   ✅ {inseridos} registros migrados de {tabela}")
    total_migrado += inseridos

# 4. Fechar conexões
sqlite_conn.close()
mysql_conn.close()

print("\n" + "=" * 60)
print(f"🎉 MIGRAÇÃO CONCLUÍDA! {total_migrado} registros migrados.")
print("=" * 60)