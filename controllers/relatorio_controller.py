import base64
import json
from decimal import Decimal
from html import escape
from pathlib import Path

from flask import Blueprint, Response, render_template, request

from models.custo import Custo
from models.refeicao import Refeicao


# ============================================================
# ENCODER PERSONALIZADO PARA CONVERTER Decimal PARA float
# ============================================================
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


relatorio_bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")


# ============================================================
# ROTA PRINCIPAL - RELATÓRIOS
# ============================================================
@relatorio_bp.route("/", methods=["GET"])
def index():
    return render_template("relatorios.html", **_montar_contexto_relatorio())


# ============================================================
# ROTA PARA EXPORTAR EXCEL
# ============================================================
@relatorio_bp.route("/exportar/excel", methods=["GET"])
def exportar_excel():
    contexto = _montar_contexto_relatorio()
    html = _montar_excel_html(contexto)
    filename = _nome_arquivo(contexto["relatorio"]["titulo"], "xls")

    return Response(
        html,
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/vnd.ms-excel; charset=utf-8",
        },
    )


# ============================================================
# MONTAR CONTEXTO DO RELATÓRIO
# ============================================================
def _montar_contexto_relatorio():
    data_inicio = request.args.get("data_inicio") or None
    data_fim = request.args.get("data_fim") or None
    tipo_relatorio = request.args.get("tipo_relatorio") or "funcionario"

    relatorios = {
        "funcionario": {
            "titulo": "Alimentacoes por funcionario",
            "rotulo": "Funcionario",
            "dados": Refeicao.resumo_por_funcionario(data_inicio, data_fim),
            "valor_grafico": "quantidade",
        },
        "restaurante": {
            "titulo": "Custo por restaurante",
            "rotulo": "Restaurante",
            "dados": Refeicao.resumo_por_restaurante(data_inicio, data_fim),
            "valor_grafico": "total",
        },
        "mensal": {
            "titulo": "Custo mensal com alimentacao",
            "rotulo": "Mes",
            "dados": Refeicao.resumo_por_mes(data_inicio, data_fim),
            "valor_grafico": "total",
        },
        "custos": {
            "titulo": "Custos extras por categoria",
            "rotulo": "Categoria",
            "dados": Custo.resumo_custos(data_inicio, data_fim),
            "valor_grafico": "total",
        },
    }

    relatorio = relatorios.get(tipo_relatorio, relatorios["funcionario"])
    dados = relatorio["dados"]

    # Soma valores convertendo Decimal para float
    total_quantidade = 0
    total_valor = 0

    for item in dados:
        qtd = item.get("quantidade") or 0
        if isinstance(qtd, Decimal):
            qtd = float(qtd)
        total_quantidade += qtd

        val = item.get("total") or 0
        if isinstance(val, Decimal):
            val = float(val)
        total_valor += val

    # Montar dados do gráfico com conversão Decimal → float
    labels = []
    values = []

    for item in dados:
        labels.append(item.get("nome") or item.get("categoria") or "-")

        valor = item.get(relatorio["valor_grafico"]) or 0
        if isinstance(valor, Decimal):
            valor = float(valor)
        values.append(valor)

    chart_data = {
        "labels": labels,
        "values": values,
        "mode": "currency" if relatorio["valor_grafico"] == "total" else "number",
    }

    return {
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "tipo_relatorio": tipo_relatorio,
        "relatorio": relatorio,
        "dados": dados,
        "total_quantidade": total_quantidade,
        "total_valor": total_valor,
        "chart_data": json.dumps(chart_data, cls=DecimalEncoder),
        "opcoes_relatorio": [
            ("funcionario", "Alimentacoes por funcionario"),
            ("restaurante", "Custo por restaurante"),
            ("mensal", "Custo mensal"),
            ("custos", "Custos extras por categoria"),
        ],
    }


# ============================================================
# MONTAR HTML PARA EXPORTAÇÃO EXCEL
# ============================================================
def _montar_excel_html(contexto):
    relatorio = contexto["relatorio"]
    linhas = []

    for item in contexto["dados"]:
        nome = item.get("nome") or item.get("categoria") or "-"

        quantidade = item.get("quantidade") or 0
        if isinstance(quantidade, Decimal):
            quantidade = float(quantidade)

        total = item.get("total") or 0
        if isinstance(total, Decimal):
            total = float(total)

        linhas.append(
            f"""
            <tr>
                <td>{escape(str(nome))}</td>
                <td>{quantidade}</td>
                <td>{total:.2f}</td>
            </tr>
            """
        )

    periodo = _formatar_periodo(contexto["data_inicio"], contexto["data_fim"])

    return f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            table {{ border-collapse: collapse; }}
            th, td {{ border: 1px solid #999; padding: 6px; }}
            th {{ background: #f7d69a; color: #2f3033; }}
            .brand {{ color: #2f3033; font-weight: bold; margin-bottom: 12px; }}
            .brand img {{ height: 52px; vertical-align: middle; }}
        </style>
    </head>
    <body>
        <div class="brand">
            <img src="{_logo_data_uri()}" alt="Minasfalto">
            MINASFALTO
        </div>
        <h2>{escape(relatorio["titulo"])}</h2>
        <p>Periodo: {escape(periodo)}</p>
        <table>
            <thead>
                <tr>
                    <th>{escape(relatorio["rotulo"])}</th>
                    <th>Qtd.</th>
                    <th>Total</th>
                </tr>
            </thead>
            <tbody>
                {''.join(linhas)}
                <tr>
                    <th>Total geral</th>
                    <th>{contexto["total_quantidade"]}</th>
                    <th>{contexto["total_valor"]:.2f}</th>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """


def _formatar_periodo(data_inicio, data_fim):
    if data_inicio and data_fim:
        return f"{data_inicio} ate {data_fim}"
    if data_inicio:
        return f"A partir de {data_inicio}"
    if data_fim:
        return f"Ate {data_fim}"
    return "Todos os periodos"


def _nome_arquivo(titulo, extensao):
    slug = "".join(char.lower() if char.isalnum() else "_" for char in titulo)
    slug = "_".join(part for part in slug.split("_") if part)
    return f"{slug}.{extensao}"


def _logo_data_uri():
    logo_path = Path(__file__).resolve().parent.parent / "logo.jpg"

    if not logo_path.exists():
        return ""

    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"