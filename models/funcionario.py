from database import execute, fetch_all, fetch_one


class Funcionario:
    @staticmethod
    def listar(apenas_ativos=False):
        query = "SELECT * FROM funcionarios"
        params = ()

        if apenas_ativos:
            query += " WHERE ativo = TRUE"

        query += " ORDER BY nome"
        return fetch_all(query, params)

    @staticmethod
    def buscar_por_id(funcionario_id):
        return fetch_one("SELECT * FROM funcionarios WHERE id = %s", (funcionario_id,))

    @staticmethod
    def criar(nome, setor):
        return execute(
            """
            INSERT INTO funcionarios (nome, setor)
            VALUES (%s, %s)
            """,
            (nome, setor),
        )

    @staticmethod
    def atualizar(funcionario_id, nome, setor, ativo):
        return execute(
            """
            UPDATE funcionarios
               SET nome = %s, setor = %s, ativo = %s
             WHERE id = %s
            """,
            (nome, setor, ativo, funcionario_id),
        )

    @staticmethod
    def excluir(funcionario_id):
        return execute("DELETE FROM funcionarios WHERE id = %s", (funcionario_id,))

    @staticmethod
    def possui_refeicoes(funcionario_id):
        result = fetch_one(
            "SELECT COUNT(*) AS total FROM refeicoes WHERE funcionario_id = %s",
            (funcionario_id,),
        )
        return bool(result and result["total"])

    @staticmethod
    def count(apenas_ativos=False):
        query = "SELECT COUNT(*) AS total FROM funcionarios"
        if apenas_ativos:
            query += " WHERE ativo = TRUE"
        result = fetch_one(query)
        return result["total"] if result else 0
