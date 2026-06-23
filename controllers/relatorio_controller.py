import base64
import json
import unicodedata
from html import escape
from pathlib import Path

from flask import Blueprint, Response, render_template, request

from models.custo import Custo
from models.refeicao import Refeicao

relatorio_bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")


@relatorio_bp.route("/", methods=["GET"])
def index():
    contexto = _montar_contexto_relatorio()

    return render_template("relatorios.html", **contexto)


@relatorio_bp.route("/exportar/excel", methods=["GET"])
def exportar_excel():
    contexto = _montar_contexto_relatorio()
    relatorio = contexto["relatorio"]
    dados = contexto["dados"]
    html = _montar_excel_html(contexto)
    filename = _nome_arquivo(relatorio["titulo"], "xls")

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
    relatorio = contexto["relatorio"]
    pdf = _montar_pdf(contexto)
    filename = _nome_arquivo(relatorio["titulo"], "pdf")

    return Response(
        pdf,
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "application/pdf",
        },
    )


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
    total_quantidade = sum((item.get("quantidade") or 0) for item in dados)
    total_valor = sum((item.get("total") or 0) for item in dados)
    chart_data = {
        "labels": [item.get("nome") or item.get("categoria") or "-" for item in dados],
        "values": [item.get(relatorio["valor_grafico"]) or 0 for item in dados],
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
        "chart_data": json.dumps(chart_data),
        "opcoes_relatorio": [
            ("funcionario", "Alimentacoes por funcionario"),
            ("restaurante", "Custo por restaurante"),
            ("mensal", "Custo mensal"),
            ("custos", "Custos extras por categoria"),
        ],
    }


def _montar_excel_html(contexto):
    relatorio = contexto["relatorio"]
    linhas = []

    for item in contexto["dados"]:
        nome = item.get("nome") or item.get("categoria") or "-"
        quantidade = item.get("quantidade") or 0
        total = item.get("total") or 0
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


def _montar_pdf(contexto):
    relatorio = contexto["relatorio"]
    periodo = _formatar_periodo(contexto["data_inicio"], contexto["data_fim"])
    linhas_tabela = [
        {
            "nome": item.get("nome") or item.get("categoria") or "-",
            "quantidade": item.get("quantidade") or 0,
            "total": item.get("total") or 0,
        }
        for item in contexto["dados"]
    ]
    pages = _montar_paginas_pdf(contexto, relatorio, periodo, linhas_tabela)
    return _criar_pdf(pages)


def _montar_paginas_pdf(contexto, relatorio, periodo, linhas_tabela):
    linhas_primeira_pagina = 9
    linhas_por_pagina = 26
    pages = [_pdf_primeira_pagina(contexto, relatorio, periodo, linhas_tabela[:linhas_primeira_pagina])]
    restantes = linhas_tabela[linhas_primeira_pagina:]

    for inicio in range(0, len(restantes), linhas_por_pagina):
        pages.append(_pdf_pagina_tabela(relatorio, periodo, restantes[inicio : inicio + linhas_por_pagina]))

    if not linhas_tabela:
        pages[0].extend(_pdf_text(48, 25, "Sem dados no periodo selecionado.", 10, "0.35 0.41 0.49"))

    return pages


def _pdf_primeira_pagina(contexto, relatorio, periodo, linhas):
    comandos = []
    comandos.extend(_pdf_rect(0, 545, 842, 50, "0.98 0.94 0.86"))
    comandos.extend(_pdf_logo(40, 557, 24))
    comandos.extend(_pdf_text(76, 565, "MINASFALTO", 9, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(76, 552, "Relatorio gerencial", 8, "0.31 0.30 0.28"))
    comandos.extend(_pdf_text(190, 568, relatorio["titulo"], 17, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(190, 550, f"Periodo: {periodo}", 9, "0.31 0.30 0.28"))
    comandos.extend(_pdf_card(40, 492, 220, 42, "Total de alimentacoes", str(contexto["total_quantidade"])))
    comandos.extend(_pdf_card(278, 492, 220, 42, "Valor total", _moeda(contexto["total_valor"])))
    comandos.extend(_pdf_card(516, 492, 220, 42, "Itens no relatorio", str(len(contexto["dados"]))))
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
    comandos.extend(_pdf_text(x, y + height + 14, "Grafico do relatorio selecionado", 11, "0.18 0.18 0.19"))
    comandos.extend(_pdf_text(x + width - 220, y + height + 14, f"Indicador: {relatorio['titulo']}"[:42], 8, "0.31 0.30 0.28"))
    comandos.extend(_pdf_rect(x, y, width, height, "1 1 1", "0.86 0.81 0.72"))

    if not labels:
        comandos.extend(_pdf_text(x + 20, y + height - 34, "Sem dados para gerar grafico.", 10, "0.40 0.46 0.53"))
        return comandos

    plot_x = x + 48
    plot_y = y + 72
    plot_w = width - 72
    plot_h = height - 124
    max_value = max(max(values), 1)

    for step in range(0, 6):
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
        comandos.extend(_pdf_text(x + width - 210, row_y + 5, str(linha["quantidade"]), 8, "0.08 0.12 0.20"))
        comandos.extend(_pdf_text(x + width - 120, row_y + 5, _moeda(linha["total"]), 8, "0.08 0.12 0.20"))

    return comandos


def _criar_pdf(pages):
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    page_refs = []
    next_object = 3

    for page_commands in pages:
        content_object = next_object + 1
        page_refs.append(f"{next_object} 0 R")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] "
            f"/Resources << /Font << /F1 {len(pages) * 2 + 3} 0 R >> >> "
            f"/Contents {content_object} 0 R >>"
        )
        stream = "\n".join(page_commands)
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        next_object += 2

    objects.insert(1, f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(pages)} >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = "%PDF-1.4\n"
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf.encode("latin-1", errors="replace")))
        pdf += f"{index} 0 obj\n{obj}\nendobj\n"

    xref_offset = len(pdf.encode("latin-1", errors="replace"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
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
        comandos.append(f"{stroke} RG")
        comandos.append(f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re B")
    else:
        comandos.append(f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re f")
    comandos.append("Q")
    return comandos


def _pdf_logo(x, y, size):
    comandos = []
    gold = "0.96 0.65 0.16"
    dark = "0.18 0.18 0.19"
    unit = size / 3
    comandos.extend(_pdf_triangle(x + unit * 0.2, y + unit * 1.0, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 1.05, y + unit * 1.0, unit * 0.85, gold))
    comandos.extend(_pdf_triangle(x + unit * 1.9, y + unit * 1.0, unit * 0.85, gold))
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


def _valor_grafico(valor, mode):
    if mode == "currency":
        return _moeda(valor).replace(",00", "")

    return str(round(valor))


def _nome_arquivo(titulo, extensao):
    slug = (
        titulo.lower()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("ç", "c")
        .replace("ã", "a")
        .replace("õ", "o")
    )
    return f"{slug}.{extensao}"


def _nome_arquivo(titulo, extensao):
    slug = unicodedata.normalize("NFD", titulo.lower())
    slug = "".join(char for char in slug if unicodedata.category(char) != "Mn")
    slug = "".join(char if char.isalnum() else "_" for char in slug)
    slug = "_".join(part for part in slug.split("_") if part)
    return f"{slug}.{extensao}"


def _logo_data_uri():
    logo_path = Path(__file__).resolve().parent.parent / "logo.jpg"

    if not logo_path.exists():
        return ""

    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"
