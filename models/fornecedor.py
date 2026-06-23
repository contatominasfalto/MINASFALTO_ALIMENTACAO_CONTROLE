from database import execute, fetch_all, fetch_one


class Fornecedor:
    @staticmethod
    def listar(apenas_ativos=False):
        query = "SELECT * FROM fornecedores"
        params = ()

        if apenas_ativos:
            query += " WHERE ativo = 1"

        query += " ORDER BY nome"
        return fetch_all(query, params)

    @staticmethod
    def buscar_por_id(fornecedor_id):
        return fetch_one("SELECT * FROM fornecedores WHERE id = %s", (fornecedor_id,))

    @staticmethod
    def criar(nome, valor_refeicao, ativo=1):
        return execute(
            """
            INSERT INTO fornecedores (nome, valor_refeicao, ativo)
            VALUES (%s, %s, %s)
            """,
            (nome, valor_refeicao, ativo),
        )

    @staticmethod
    def atualizar(fornecedor_id, nome, valor_refeicao, ativo):
        return execute(
            """
            UPDATE fornecedores
               SET nome = %s, valor_refeicao = %s, ativo = %s
             WHERE id = %s
            """,
            (nome, valor_refeicao, ativo, fornecedor_id),
        )

    @staticmethod
    def excluir(fornecedor_id):
        return execute("DELETE FROM fornecedores WHERE id = %s", (fornecedor_id,))

    @staticmethod
    def possui_refeicoes(fornecedor_id):
        result = fetch_one(
            "SELECT COUNT(*) AS total FROM refeicoes WHERE fornecedor_id = %s",
            (fornecedor_id,),
        )
        return bool(result and result["total"])
