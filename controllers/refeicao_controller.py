from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.fornecedor import Fornecedor
from models.funcionario import Funcionario
from models.refeicao import Refeicao

refeicao_bp = Blueprint("refeicoes", __name__, url_prefix="/lancamentos")


@refeicao_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        editando = request.form.get("editando") == "1"
        original_numero_nota = request.form.get("original_numero_nota", "").strip()
        original_data_refeicao = request.form.get("original_data_refeicao")
        original_fornecedor_id = request.form.get("original_fornecedor_id")
        original_refeicao_id = request.form.get("original_refeicao_id") or None
        fornecedor_id = request.form.get("fornecedor_id")
        numero_nota = request.form.get("numero_nota", "").strip()
        tipo = request.form.get("tipo")
        data_refeicao = request.form.get("data_refeicao")
        valor_unitario_form = request.form.get("valor_unitario", "").strip()
        valor_extra = request.form.get("valor_extra") or "0"
        observacao = request.form.get("observacao", "").strip() or None
        funcionarios_ids = request.form.getlist("funcionario_id")
        quantidades = request.form.getlist("quantidade")

        fornecedor = Fornecedor.buscar_por_id(fornecedor_id) if fornecedor_id else None
        try:
            valor_unitario_informado = float(valor_unitario_form.replace(",", "."))
        except (TypeError, ValueError):
            valor_unitario_informado = None

        itens = [
            (funcionario_id, quantidade)
            for funcionario_id, quantidade in zip(funcionarios_ids, quantidades)
            if funcionario_id and quantidade
        ]

        if (
            not fornecedor_id
            or not tipo
            or not data_refeicao
            or not itens
            or valor_unitario_informado is None
            or valor_unitario_informado < 0
        ):
            flash("Preencha todos os campos obrigatorios.", "warning")
        elif not fornecedor:
            flash("Restaurante/fornecedor nao encontrado.", "warning")
        else:
            valor_unitario = valor_unitario_informado

            if editando:
                itens_originais = Refeicao.buscar_grupo(
                    original_numero_nota,
                    original_data_refeicao,
                    original_fornecedor_id,
                    original_refeicao_id,
                )

                if not itens_originais:
                    flash("Nota original nao encontrada para edicao.", "warning")
                    return redirect(url_for("refeicoes.index"))

                Refeicao.excluir_grupo(
                    original_numero_nota,
                    original_data_refeicao,
                    original_fornecedor_id,
                    original_refeicao_id,
                )

            valor_extra_float = float(valor_extra or 0)
            lancamentos = 0

            for index, (funcionario_id, quantidade) in enumerate(itens):
                quantidade_int = int(quantidade)
                extra_item = valor_extra_float if index == 0 else 0
                valor_total = (quantidade_int * valor_unitario) + extra_item
                Refeicao.criar(
                    funcionario_id,
                    fornecedor_id,
                    numero_nota or None,
                    tipo,
                    data_refeicao,
                    quantidade_int,
                    valor_unitario,
                    extra_item,
                    valor_total,
                    observacao,
                )
                lancamentos += 1

            acao = "atualizada" if editando else "lancada"
            flash(f"Nota {acao} com {lancamentos} funcionario(s).", "success")

        return redirect(url_for("refeicoes.index"))

    nota_edicao = _buscar_nota_edicao()
    funcionarios = Funcionario.listar(apenas_ativos=True)
    fornecedores = Fornecedor.listar(apenas_ativos=True)
    refeicoes = Refeicao.listar()
    return render_template(
        "lancamentos.html",
        funcionarios=funcionarios,
        fornecedores=fornecedores,
        refeicoes=refeicoes,
        notas=_agrupar_refeicoes_por_nota(refeicoes),
        nota_edicao=nota_edicao,
        tipos=["cafe", "almoco", "jantar", "lanche"],
    )


@refeicao_bp.route("/excluir", methods=["POST"])
def excluir_nota():
    numero_nota = request.form.get("numero_nota", "").strip()
    data_refeicao = request.form.get("data_refeicao")
    fornecedor_id = request.form.get("fornecedor_id")
    refeicao_id = request.form.get("refeicao_id") or None

    itens = Refeicao.buscar_grupo(numero_nota, data_refeicao, fornecedor_id, refeicao_id)

    if not itens:
        flash("Nota nao encontrada.", "warning")
    else:
        Refeicao.excluir_grupo(numero_nota, data_refeicao, fornecedor_id, refeicao_id)
        flash("Nota excluida com sucesso.", "success")

    return redirect(url_for("refeicoes.index"))


def _buscar_nota_edicao():
    editar = request.args.get("editar")

    if editar != "1":
        return None

    numero_nota = request.args.get("numero_nota", "").strip()
    data_refeicao = request.args.get("data_refeicao")
    fornecedor_id = request.args.get("fornecedor_id")
    refeicao_id = request.args.get("refeicao_id") or None
    itens = Refeicao.buscar_grupo(numero_nota, data_refeicao, fornecedor_id, refeicao_id)

    if not itens:
        flash("Nota nao encontrada para edicao.", "warning")
        return None

    primeiro = itens[0]
    return {
        "original_numero_nota": numero_nota,
        "original_data_refeicao": data_refeicao,
        "original_fornecedor_id": fornecedor_id,
        "original_refeicao_id": refeicao_id,
        "fornecedor_id": primeiro["fornecedor_id"],
        "numero_nota": primeiro["numero_nota"] or "",
        "tipo": primeiro["tipo"],
        "data_refeicao": primeiro["data_refeicao"],
        "valor_unitario": primeiro["valor_unitario"] or 0,
        "valor_extra": sum(item["valor_extra"] or 0 for item in itens),
        "observacao": primeiro["observacao"] or "",
        "itens": itens,
    }


def _agrupar_refeicoes_por_nota(refeicoes):
    notas = []
    indices = {}

    for refeicao in refeicoes:
        chave = (
            refeicao["numero_nota"] or f"sem-nota-{refeicao['id']}",
            refeicao["data_refeicao"],
            refeicao["fornecedor_nome"],
        )

        if chave not in indices:
            indices[chave] = len(notas)
            notas.append(
                {
                    "refeicao_id": refeicao["id"] if not refeicao["numero_nota"] else None,
                    "fornecedor_id": refeicao["fornecedor_id"],
                    "numero_nota_param": refeicao["numero_nota"] or "",
                    "numero_nota": refeicao["numero_nota"] or "-",
                    "data_refeicao": refeicao["data_refeicao"],
                    "fornecedor_nome": refeicao["fornecedor_nome"],
                    "tipos": [],
                    "funcionarios": [],
                    "quantidade": 0,
                    "valor_extra": 0,
                    "valor": 0,
                }
            )

        nota = notas[indices[chave]]
        tipo = refeicao["tipo"].capitalize()
        if tipo not in nota["tipos"]:
            nota["tipos"].append(tipo)

        nota["funcionarios"].append(
            f"{refeicao['funcionario_nome']} ({refeicao['quantidade']})"
        )
        nota["quantidade"] += refeicao["quantidade"] or 0
        nota["valor_extra"] += refeicao["valor_extra"] or 0
        nota["valor"] += refeicao["valor"] or 0

    for nota in notas:
        total_funcionarios = len(nota["funcionarios"])
        primeiros = nota["funcionarios"][:3]
        nota["funcionarios_resumo"] = ", ".join(primeiros)

        if total_funcionarios > 3:
            nota["funcionarios_resumo"] += f" + {total_funcionarios - 3} funcionario(s)"

        nota["funcionarios_detalhe"] = ", ".join(nota["funcionarios"])
        nota["total_funcionarios"] = total_funcionarios

    return notas
