import base64
import json
from datetime import datetime
from decimal import Decimal
from html import escape
from pathlib import Path

from flask import Blueprint, Response, render_template, request

from models.custo import Custo
from models.fornecedor import Fornecedor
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


@relatorio_bp.route("/exportar/pdf", methods=["GET"])
def exportar_pdf():
    contexto = _montar_contexto_relatorio()
    pdf = _montar_pdf(contexto)
    filename = _nome_arquivo(contexto["relatorio"]["titulo"], "pdf")

    return Response(
        pdf,
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/pdf",
        },
    )


# ============================================================
# MONTAR CONTEXTO DO RELATÓRIO
# ============================================================
def _montar_contexto_relatorio():
    data_inicio = request.args.get("data_inicio") or None
    data_fim = request.args.get("data_fim") or None
    tipo_relatorio = request.args.get("tipo_relatorio") or "funcionario"
    fornecedor_id = _fornecedor_id_valido(request.args.get("fornecedor_id"))
    fornecedores = Fornecedor.listar()
    fornecedor_selecionado = next(
        (item for item in fornecedores if item["id"] == fornecedor_id),
        None,
    )
    if fornecedor_id and not fornecedor_selecionado:
        fornecedor_id = None

    relatorios = {
        "funcionario": {
            "titulo": "Alimentacoes por funcionario",
            "rotulo": "Funcionario",
            "rotulo_itens": "Funcionarios listados",
            "dados": Refeicao.resumo_por_funcionario(
                data_inicio, data_fim, fornecedor_id
            ),
            "valor_grafico": "quantidade",
        },
        "restaurante": {
            "titulo": "Custo por restaurante",
            "rotulo": "Restaurante",
            "rotulo_itens": "Restaurantes listados",
            "dados": Refeicao.resumo_por_restaurante(
                data_inicio, data_fim, fornecedor_id
            ),
            "valor_grafico": "total",
        },
        "mensal": {
            "titulo": "Custo mensal com alimentacao",
            "rotulo": "Mes",
            "rotulo_itens": "Meses no periodo",
            "dados": Refeicao.resumo_por_mes(data_inicio, data_fim, fornecedor_id),
            "valor_grafico": "total",
        },
        "custos": {
            "titulo": "Custos extras por categoria",
            "rotulo": "Categoria",
            "rotulo_itens": "Categorias listadas",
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
        "fornecedor_id": fornecedor_id,
        "fornecedores": fornecedores,
        "fornecedor_selecionado": fornecedor_selecionado,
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


def _fornecedor_id_valido(valor):
    try:
        fornecedor_id = int(valor)
    except (TypeError, ValueError):
        return None

    return fornecedor_id if fornecedor_id > 0 else None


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
                <td>{_inteiro(quantidade)}</td>
                <td>{_moeda(total)}</td>
            </tr>
            """
        )

    periodo = _formatar_periodo(contexto["data_inicio"], contexto["data_fim"])
    restaurante = contexto.get("fornecedor_selecionado")
    restaurante_texto = restaurante["nome"] if restaurante else "Todos"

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
        <p>Restaurante: {escape(restaurante_texto)}</p>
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
                    <th>{_inteiro(contexto["total_quantidade"])}</th>
                    <th>{_moeda(contexto["total_valor"])}</th>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """


def _montar_pdf(contexto):
    relatorio = contexto["relatorio"]
    periodo = _formatar_periodo(contexto["data_inicio"], contexto["data_fim"])
    linhas = [
        {
            "nome": item.get("nome") or item.get("categoria") or "-",
            "quantidade": float(item.get("quantidade") or 0),
            "total": float(item.get("total") or 0),
        }
        for item in contexto["dados"]
    ]
    return _criar_pdf(_montar_paginas_pdf(contexto, relatorio, periodo, linhas))


def _montar_paginas_pdf(contexto, relatorio, periodo, linhas):
    primeira = 9
    por_pagina = 26
    paginas = [_pdf_primeira_pagina(contexto, relatorio, periodo, linhas[:primeira])]
    restantes = linhas[primeira:]

    for inicio in range(0, len(restantes), por_pagina):
        paginas.append(
            _pdf_pagina_tabela(relatorio, periodo, restantes[inicio : inicio + por_pagina])
        )

    if not linhas:
        paginas[0].extend(
            _pdf_text(48, 25, "Sem dados no periodo selecionado.", 10, "0.35 0.41 0.49")
        )

    return paginas


def _pdf_primeira_pagina(contexto, relatorio, periodo, linhas):
    comandos = []
    comandos.extend(_pdf_rect(0, 545, 842, 50, "0.98 0.94 0.86"))
    comandos.extend(_pdf_logo(40, 557, 24))
    comandos.extend(_pdf_text(76, 565, "MINASFALTO", 9, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(76, 552, "Relatorio gerencial", 8, "0.31 0.30 0.28"))
    comandos.extend(_pdf_text(190, 568, relatorio["titulo"], 17, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(190, 550, f"Periodo: {periodo}", 9, "0.31 0.30 0.28"))
    restaurante = contexto.get("fornecedor_selecionado")
    restaurante_texto = restaurante["nome"] if restaurante else "Todos"
    comandos.extend(
        _pdf_text(500, 550, f"Restaurante: {restaurante_texto}"[:52], 9, "0.31 0.30 0.28")
    )
    comandos.extend(
        _pdf_card(40, 492, 220, 42, "Total de alimentacoes", _inteiro(contexto["total_quantidade"]))
    )
    comandos.extend(_pdf_card(278, 492, 220, 42, "Valor total", _moeda(contexto["total_valor"])))
    comandos.extend(
        _pdf_card(
            516,
            492,
            220,
            42,
            relatorio["rotulo_itens"],
            str(len(contexto["dados"])),
        )
    )
    comandos.extend(_pdf_chart(40, 245, 760, 220, contexto, relatorio))
    comandos.extend(_pdf_table(40, 40, 760, relatorio, linhas))
    return comandos


def _pdf_pagina_tabela(relatorio, periodo, linhas):
    comandos = []
    comandos.extend(_pdf_rect(0, 545, 842, 50, "0.98 0.94 0.86"))
    comandos.extend(_pdf_logo(40, 557, 24))
    comandos.extend(_pdf_text(76, 565, "MINASFALTO", 9, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(190, 565, relatorio["titulo"], 15, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(190, 548, f"Periodo: {periodo}", 9, "0.31 0.30 0.28"))
    comandos.extend(_pdf_table(40, 55, 760, relatorio, linhas, max_rows=26))
    return comandos


def _pdf_card(x, y, width, height, titulo, valor):
    comandos = []
    comandos.extend(_pdf_rect(x, y, width, height, "1.00 0.98 0.93", "0.88 0.78 0.60"))
    comandos.extend(_pdf_rect(x, y + height - 4, width, 4, "0.96 0.65 0.16"))
    comandos.extend(_pdf_text(x + 12, y + 26, titulo, 8, "0.42 0.40 0.36"))
    comandos.extend(_pdf_text(x + 12, y + 10, valor, 14, "0.18 0.18 0.19"))
    return comandos


def _pdf_chart(x, y, width, height, contexto, relatorio):
    chart = json.loads(contexto["chart_data"])
    labels = chart.get("labels", [])
    values = [float(value or 0) for value in chart.get("values", [])]
    mode = chart.get("mode", "number")
    comandos = []
    comandos.extend(
        _pdf_text(x, y + height + 14, "Grafico do relatorio selecionado", 11, "0.18 0.18 0.19")
    )
    comandos.extend(
        _pdf_text(
            x + width - 220,
            y + height + 14,
            f"Indicador: {relatorio['titulo']}"[:42],
            8,
            "0.31 0.30 0.28",
        )
    )
    comandos.extend(_pdf_rect(x, y, width, height, "1 1 1", "0.86 0.81 0.72"))

    if not labels:
        comandos.extend(
            _pdf_text(x + 20, y + height - 34, "Sem dados para gerar grafico.", 10, "0.40 0.46 0.53")
        )
        return comandos

    plot_x = x + 48
    plot_y = y + 72
    plot_w = width - 72
    plot_h = height - 124
    max_value = max(max(values), 1)

    for step in range(6):
        line_y = plot_y + (plot_h / 5) * step
        value = (max_value / 5) * step
        comandos.append("0.86 0.83 0.77 RG")
        comandos.append(f"0.6 w {plot_x:.2f} {line_y:.2f} m {plot_x + plot_w:.2f} {line_y:.2f} l S")
        comandos.extend(_pdf_text(x + 8, line_y - 3, _valor_grafico(value, mode), 7, "0.40 0.46 0.53"))

    gap = 3 if len(labels) > 50 else 4
    bar_w = max(3, (plot_w - gap * (len(labels) - 1)) / max(len(labels), 1))
    label_font = 4 if len(labels) > 24 else 5
    value_font = 5 if len(labels) > 55 else 6
    label_limit = 14 if len(labels) > 24 else 18

    for index, (label, value) in enumerate(zip(labels, values)):
        bar_h = (value / max_value) * plot_h
        bar_x = plot_x + index * (bar_w + gap)
        comandos.extend(_pdf_rect(bar_x, plot_y, bar_w, bar_h, "0.96 0.65 0.16"))
        comandos.extend(
            _pdf_text_centered(
                bar_x + bar_w / 2,
                plot_y + bar_h + 4,
                _valor_grafico(value, mode),
                value_font,
                "0.18 0.18 0.19",
            )
        )
        comandos.extend(
            _pdf_text_rotated(
                bar_x + bar_w / 2 - 1,
                plot_y - 6,
                str(label)[:label_limit],
                label_font,
                "0.31 0.30 0.28",
            )
        )

    return comandos


def _pdf_table(x, y, width, relatorio, linhas, max_rows=18):
    comandos = []
    row_h = 16
    table_top = y + row_h * (min(len(linhas), max_rows) + 1)
    comandos.extend(_pdf_text(x, table_top + 14, "Dados do relatorio", 11, "0.18 0.18 0.19"))
    comandos.extend(_pdf_rect(x, table_top - row_h, width, row_h, "0.98 0.90 0.75", "0.80 0.70 0.56"))
    comandos.extend(_pdf_text(x + 8, table_top - 11, relatorio["rotulo"], 8, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(x + width - 210, table_top - 11, "Qtd.", 8, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(x + width - 120, table_top - 11, "Total", 8, "0.18 0.18 0.19"))

    for index, linha in enumerate(linhas[:max_rows]):
        row_y = table_top - row_h * (index + 2)
        fill = "1 1 1" if index % 2 == 0 else "0.97 0.98 0.99"
        comandos.extend(_pdf_rect(x, row_y, width, row_h, fill, "0.88 0.91 0.94"))
        comandos.extend(_pdf_text(x + 8, row_y + 5, str(linha["nome"])[:62], 8, "0.08 0.12 0.20"))
        comandos.extend(_pdf_text(x + width - 210, row_y + 5, _inteiro(linha["quantidade"]), 8, "0.08 0.12 0.20"))
        comandos.extend(_pdf_text(x + width - 120, row_y + 5, _moeda(linha["total"]), 8, "0.08 0.12 0.20"))

    return comandos


def _criar_pdf(paginas):
    objetos = ["<< /Type /Catalog /Pages 2 0 R >>"]
    referencias = []
    proximo = 3

    for comandos in paginas:
        objeto_conteudo = proximo + 1
        referencias.append(f"{proximo} 0 R")
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] "
            f"/Resources << /Font << /F1 {len(paginas) * 2 + 3} 0 R >> >> "
            f"/Contents {objeto_conteudo} 0 R >>"
        )
        stream = "\n".join(comandos)
        objetos.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        proximo += 2

    objetos.insert(1, f"<< /Type /Pages /Kids [{' '.join(referencias)}] /Count {len(paginas)} >>")
    objetos.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = "%PDF-1.4\n"
    offsets = [0]
    for index, objeto in enumerate(objetos, start=1):
        offsets.append(len(pdf.encode("latin-1", errors="replace")))
        pdf += f"{index} 0 obj\n{objeto}\nendobj\n"

    xref_offset = len(pdf.encode("latin-1", errors="replace"))
    pdf += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF"
    )
    return pdf.encode("latin-1", errors="replace")


def _pdf_text(x, y, texto, size=10, color="0 0 0"):
    return [
        "BT",
        f"{color} rg",
        f"/F1 {size} Tf",
        f"{x:.2f} {y:.2f} Td",
        f"({_pdf_escape(texto)}) Tj",
        "ET",
    ]


def _pdf_text_rotated(x, y, texto, size=7, color="0 0 0"):
    return [
        "BT",
        f"{color} rg",
        f"/F1 {size} Tf",
        f"0 -1 1 0 {x:.2f} {y:.2f} Tm",
        f"({_pdf_escape(texto)}) Tj",
        "ET",
    ]


def _pdf_text_centered(x, y, texto, size=7, color="0 0 0"):
    width = len(str(texto)) * size * 0.28
    return _pdf_text(x - width, y, texto, size, color)


def _pdf_rect(x, y, width, height, fill, stroke=None):
    comandos = ["q", f"{fill} rg"]
    if stroke:
        comandos.extend([f"{stroke} RG", f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re B"])
    else:
        comandos.append(f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re f")
    comandos.append("Q")
    return comandos


def _pdf_logo(x, y, size):
    comandos = []
    gold = "0.96 0.65 0.16"
    unit = size / 3
    comandos.extend(_pdf_triangle(x + unit * 0.2, y + unit, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 1.05, y + unit, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 1.9, y + unit, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 0.63, y + unit * 1.86, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 1.48, y + unit * 1.86, unit * 0.85, gold))
    return comandos


def _pdf_triangle(x, y, size, fill):
    height = size * 0.86
    return [
        "q",
        f"{fill} rg",
        f"{x:.2f} {y:.2f} m",
        f"{x + size:.2f} {y:.2f} l",
        f"{x + size / 2:.2f} {y + height:.2f} l",
        "h f",
        "Q",
    ]


def _pdf_escape(texto):
    return (
        str(texto)
        .encode("latin-1", errors="replace")
        .decode("latin-1")
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _formatar_periodo(data_inicio, data_fim):
    if data_inicio and data_fim:
        return f"{data_inicio} ate {data_fim}"
    if data_inicio:
        return f"A partir de {data_inicio}"
    if data_fim:
        return f"Ate {data_fim}"
    return "Todos os periodos"


def _moeda(valor):
    return f"R$ {float(valor or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _inteiro(valor):
    return f"{int(float(valor or 0)):,}".replace(",", ".")


def _valor_grafico(valor, mode):
    if mode == "currency":
        return _moeda(valor)
    return _inteiro(round(valor))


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
