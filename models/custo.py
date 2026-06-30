from database import execute, fetch_all, fetch_one


class Custo:
    @staticmethod
    def listar():
        return fetch_all("SELECT * FROM custos ORDER BY data_custo DESC, id DESC")

    @staticmethod
    def buscar_por_id(custo_id):
        return fetch_one("SELECT * FROM custos WHERE id = %s", (custo_id,))

    @staticmethod
    def criar(descricao, categoria, valor, data_custo):
        return execute(
            """
            INSERT INTO custos (descricao, categoria, valor, data_custo)
            VALUES (%s, %s, %s, %s)
            """,
            (descricao, categoria, valor, data_custo),
        )

    @staticmethod
    def atualizar(custo_id, descricao, categoria, valor, data_custo):
        return execute(
            """
            UPDATE custos
               SET descricao = %s, categoria = %s, valor = %s, data_custo = %s
             WHERE id = %s
            """,
            (descricao, categoria, valor, data_custo, custo_id),
        )

    @staticmethod
    def excluir(custo_id):
        return execute("DELETE FROM custos WHERE id = %s", (custo_id,))

    @staticmethod
    def total_geral():
        result = fetch_one(
            """
            SELECT
                COALESCE((SELECT SUM(valor) FROM refeicoes), 0) +
                COALESCE((SELECT SUM(valor) FROM custos), 0) AS total
            """
        )
        return result["total"] if result else 0

    @staticmethod
    def estatisticas_dashboard():
        return fetch_one(
            """
            SELECT
                COALESCE(SUM(valor), 0) AS total,
                COALESCE(SUM(CASE
                    WHEN data_custo >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01')
                    THEN valor ELSE 0 END), 0) AS total_mes
            FROM custos
            """
        ) or {"total": 0, "total_mes": 0}

    @staticmethod
    def resumo_custos(data_inicio=None, data_fim=None):
        query = """
            SELECT categoria, COUNT(*) AS quantidade, COALESCE(SUM(valor), 0) AS total
            FROM custos
        """
        filters = []
        params = []

        if data_inicio:
            filters.append("data_custo >= %s")
            params.append(data_inicio)

        if data_fim:
            filters.append("data_custo <= %s")
            params.append(data_fim)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY categoria ORDER BY categoria"
        return fetch_all(query, tuple(params))
