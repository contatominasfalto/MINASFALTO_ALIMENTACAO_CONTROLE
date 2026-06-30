# Sistema de Alimentacao Minasfalto

Aplicacao Flask local para cadastro de funcionarios, restaurantes/fornecedores, custos, lancamento de notas de alimentacao e relatorios.

## Como Rodar

```powershell
.\venv\Scripts\python.exe app.py
```

Acesse:

```text
http://127.0.0.1:5000
```

## Configuracao

Crie ou ajuste o arquivo `.env`:

```env
SECRET_KEY=troque-esta-chave
USERNAME=admin
PASSWORD_SALT=troque-esta-senha
SQLITE_DATABASE=database/app.db
```

O banco local SQLite e criado automaticamente em `database/app.db`.

## Funcionalidades

- Login local por credenciais do `.env`
- Dashboard
- CRUD de funcionarios
- CRUD de restaurantes/fornecedores
- CRUD de custos
- Lancamento de notas com multiplos funcionarios
- Edicao e exclusao de notas
- Relatorios com graficos
- Exportacao de relatorios em Excel
