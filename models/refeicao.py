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
    def resumo_por_funcionario(data_inicio=None, data_fim=None, fornecedor_id=None):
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

        if fornecedor_id:
            filters.append("r.fornecedor_id = %s")
            params.append(fornecedor_id)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY f.id, f.nome ORDER BY f.nome"
        return fetch_all(query, tuple(params))

    @staticmethod
    def resumo_por_restaurante(data_inicio=None, data_fim=None, fornecedor_id=None):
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

        if fornecedor_id:
            filters.append("r.fornecedor_id = %s")
            params.append(fornecedor_id)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY fr.id, fr.nome ORDER BY total DESC"
        return fetch_all(query, tuple(params))

    @staticmethod
    def resumo_por_mes(data_inicio=None, data_fim=None, fornecedor_id=None):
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

        if fornecedor_id:
            filters.append("r.fornecedor_id = %s")
            params.append(fornecedor_id)

        if filters:
            query += " WHERE " + " AND ".join(filters)

        query += " GROUP BY substr(r.data_refeicao, 1, 7) ORDER BY nome"
        return fetch_all(query, tuple(params))

    @staticmethod
    def count():
        result = fetch_one("SELECT COUNT(*) AS total FROM refeicoes")
        return result["total"] if result else 0

    @staticmethod
    def estatisticas_dashboard():
        resumo = fetch_one(
            """
            SELECT
                COUNT(*) AS registros,
                COALESCE(SUM(quantidade), 0) AS alimentacoes,
                COALESCE(SUM(CASE WHEN valor_total > 0 THEN valor_total ELSE valor END), 0) AS custo,
                COALESCE(
                    SUM(CASE WHEN valor_total > 0 THEN valor_total ELSE valor END)
                    / NULLIF(SUM(quantidade), 0),
                    0
                ) AS custo_medio,
                COUNT(DISTINCT CASE
                    WHEN COALESCE(numero_nota, '') <> '' THEN
                        CONCAT(numero_nota, '|', data_refeicao, '|', COALESCE(fornecedor_id, 0))
                    ELSE CONCAT('registro-', id)
                END) AS lancamentos
            FROM refeicoes
            """
        ) or {}

        periodos = fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE
                    WHEN data_refeicao >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01')
                    THEN quantidade ELSE 0 END), 0) AS alimentacoes_mes,
                COALESCE(SUM(CASE
                    WHEN data_refeicao >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01')
                    THEN CASE WHEN valor_total > 0 THEN valor_total ELSE valor END
                    ELSE 0 END), 0) AS custo_mes,
                COALESCE(SUM(CASE
                    WHEN data_refeicao >= DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 MONTH), '%%Y-%%m-01')
                     AND data_refeicao < DATE_FORMAT(CURDATE(), '%%Y-%%m-01')
                    THEN quantidade ELSE 0 END), 0) AS alimentacoes_mes_anterior,
                COALESCE(SUM(CASE
                    WHEN data_refeicao >= DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 MONTH), '%%Y-%%m-01')
                     AND data_refeicao < DATE_FORMAT(CURDATE(), '%%Y-%%m-01')
                    THEN CASE WHEN valor_total > 0 THEN valor_total ELSE valor END
                    ELSE 0 END), 0) AS custo_mes_anterior
            FROM refeicoes
            """
        ) or {}

        evolucao = fetch_all(
            """
            SELECT
                DATE_FORMAT(data_refeicao, '%%Y-%%m') AS nome,
                COALESCE(SUM(quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN valor_total > 0 THEN valor_total ELSE valor END), 0) AS total
            FROM refeicoes
            WHERE data_refeicao >= DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 11 MONTH), '%%Y-%%m-01')
            GROUP BY DATE_FORMAT(data_refeicao, '%%Y-%%m')
            ORDER BY nome
            """
        )

        top_funcionarios = fetch_all(
            """
            SELECT
                f.nome,
                COALESCE(SUM(r.quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END), 0) AS total
            FROM refeicoes r
            INNER JOIN funcionarios f ON f.id = r.funcionario_id
            GROUP BY f.id, f.nome
            ORDER BY quantidade DESC, total DESC
            LIMIT 5
            """
        )

        top_restaurantes = fetch_all(
            """
            SELECT
                COALESCE(fr.nome, 'Nao informado') AS nome,
                COALESCE(SUM(r.quantidade), 0) AS quantidade,
                COALESCE(SUM(CASE WHEN r.valor_total > 0 THEN r.valor_total ELSE r.valor END), 0) AS total
            FROM refeicoes r
            LEFT JOIN fornecedores fr ON fr.id = r.fornecedor_id
            GROUP BY fr.id, fr.nome
            ORDER BY total DESC, quantidade DESC
            LIMIT 5
            """
        )

        return {
            **resumo,
            **periodos,
            "evolucao": evolucao,
            "top_funcionarios": top_funcionarios,
            "top_restaurantes": top_restaurantes,
        }
