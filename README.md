# Sistema de Alimentacao Minasfalto

Aplicacao Flask para cadastro de funcionarios, lancamento de refeicoes e relatorios de custos.

## Banco de desenvolvimento

Nesta fase o projeto usa SQLite por padrao. Ao iniciar a aplicacao, o arquivo `database/app.db` e criado automaticamente com as tabelas necessarias.

Para rodar:

```powershell
.\venv\Scripts\python.exe app.py
```

Depois acesse:

```text
http://127.0.0.1:5000
```

## Configuracao

Crie um arquivo `.env` baseado no `.env.example` quando quiser alterar configuracoes.

Para continuar usando SQLite:

```env
DB_DRIVER=sqlite
SQLITE_DATABASE=database/app.db
```

Para usar MySQL depois:

```env
DB_DRIVER=mysql
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=sua_senha
MYSQL_DATABASE=sistema_alimentacao_minasfalto
MYSQL_PORT=3306
```

Com MySQL, execute antes o script `database/schema.sql`.
