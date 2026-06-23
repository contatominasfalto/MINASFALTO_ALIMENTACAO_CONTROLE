from database import execute, fetch_all, fetch_one


class Refeicao:
    @staticmethod
    def listar(limit=None):
        query = """
            SELECT
                r.id,
                r.funcionario_id,
                r.fornecedor_id,
                r.numero_nota,
                r.tipo,
                r.data_refeicao,
                r.quantidade,
                r.valor_unitario,
                r.valor_extra,
                CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END AS valor,
                r.observacao,
                f.nome AS funcionario_nome,
                COALESCE(fr.nome, 'Nao informado') AS fornecedor_nome
            FROM refeicoes r
            INNER JOIN funcionarios f ON f.id = r.funcionario_id
            LEFT JOIN fornecedores fr ON fr.id = r.fornecedor_id
            ORDER BY r.data_refeicao DESC, r.id DESC
        """
        params = ()

        if limit:
            query += " LIMIT %s"
            params = (limit,)

        return fetch_all(query, params)

    @staticmethod
    def buscar_grupo(numero_nota, data_refeicao, fornecedor_id, refeicao_id=None):
        if refeicao_id:
            return fetch_all(
                """
                SELECT *
                  FROM refeicoes
                 WHERE id = %s
                 ORDER BY id
                """,
                (refeicao_id,),
            )

        return fetch_all(
            """
            SELECT *
              FROM refeicoes
             WHERE COALESCE(numero_nota, '') = %s
               AND data_refeicao = %s
               AND fornecedor_id = %s
             ORDER BY id
            """,
            (numero_nota or "", data_refeicao, fornecedor_id),
        )

    @staticmethod
    def criar(
        funcionario_id,
        fornecedor_id,
        numero_nota,
        tipo,
        data_refeicao,
        quantidade,
        valor_unitario,
        valor_extra,
        valor_total,
        observacao=None,
    ):
        return execute(
            """
            INSERT INTO refeicoes (
                funcionario_id,
                fornecedor_id,
                numero_nota,
                tipo,
                data_refeicao,
                quantidade,
                valor_unitario,
                valor_extra,
                valor_total,
                valor,
                observacao
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                funcionario_id,
                fornecedor_id,
                numero_nota,
                tipo,
                data_refeicao,
                quantidade,
                valor_unitario,
                valor_extra,
                valor_total,
                valor_total,
                observacao,
            ),
        )

    @staticmethod
    def excluir_grupo(numero_nota, data_refeicao, fornecedor_id, refeicao_id=None):
        if refeicao_id:
            return execute("DELETE FROM refeicoes WHERE id = %s", (refeicao_id,))

        return execute(
            """
            DELETE FROM refeicoes
             WHERE COALESCE(numero_nota, '') = %s
               AND data_refeicao = %s
               AND fornecedor_id = %s
            """,
            (numero_nota or "", data_refeicao, fornecedor_id),
        )

    @staticmethod
    def resumo_por_funcionario(data_inicio=None, data_fim=None):
        query = """
            SELECT
                f.nome,
                COALESCE(SUM(r.quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END), 0) AS total
            FROM funcionarios f
            LEFT JOIN refeicoes r ON r.funcionario_id = f.id
        """
        filters = []
        params = []

        if data_inicio:
            filters.append("r.data_refeicao >= %s")
            params.append(data_inicio)

        if data_fim:
            filters.append("r.data_refeicao <= %s")
            params.append(data_fim)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY f.id, f.nome ORDER BY f.nome"
        return fetch_all(query, tuple(params))

    @staticmethod
    def resumo_por_restaurante(data_inicio=None, data_fim=None):
        query = """
            SELECT
                COALESCE(fr.nome, 'Nao informado') AS nome,
                COALESCE(SUM(r.quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END), 0) AS total
            FROM refeicoes r
            LEFT JOIN fornecedores fr ON fr.id = r.fornecedor_id
        """
        filters = []
        params = []

        if data_inicio:
            filters.append("r.data_refeicao >= %s")
            params.append(data_inicio)

        if data_fim:
            filters.append("r.data_refeicao <= %s")
            params.append(data_fim)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY fr.id, fr.nome ORDER BY total DESC"
        return fetch_all(query, tuple(params))

    @staticmethod
    def resumo_por_mes(data_inicio=None, data_fim=None):
        query = """
            SELECT
                substr(r.data_refeicao, 1, 7) AS nome,
                COALESCE(SUM(r.quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END), 0) AS total
            FROM refeicoes r
        """
        filters = []
        params = []

        if data_inicio:
            filters.append("r.data_refeicao >= %s")
            params.append(data_inicio)

        if data_fim:
            filters.append("r.data_refeicao <= %s")
            params.append(data_fim)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY substr(r.data_refeicao, 1, 7) ORDER BY nome"
        return fetch_all(query, tuple(params))

    @staticmethod
    def count():
        result = fetch_one("SELECT COUNT(*) AS total FROM refeicoes")
        return result["total"] if result else 0
