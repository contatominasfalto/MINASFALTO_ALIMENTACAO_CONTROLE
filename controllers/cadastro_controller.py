from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.custo import Custo
from models.fornecedor import Fornecedor
from models.funcionario import Funcionario

cadastro_bp = Blueprint("cadastros", __name__, url_prefix="/cadastros")


@cadastro_bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        cadastro_tipo = request.form.get("cadastro_tipo")
        registro_id = request.form.get("id")

        if cadastro_tipo == "funcionario":
            nome = request.form.get("nome", "").strip()
            setor = request.form.get("setor", "").strip()
            ativo = 1 if request.form.get("ativo", "1") == "1" else 0

            if not nome or not setor:
                flash("Preencha nome e setor do funcionario.", "warning")
            elif registro_id:
                Funcionario.atualizar(registro_id, nome, setor, ativo)
                flash("Funcionario atualizado com sucesso.", "success")
            else:
                Funcionario.criar(nome, setor)
                flash("Funcionario cadastrado com sucesso.", "success")

        elif cadastro_tipo == "custo":
            descricao = request.form.get("descricao", "").strip()
            categoria = request.form.get("categoria", "").strip()
            valor = request.form.get("valor")
            data_custo = request.form.get("data_custo")

            if not descricao or not categoria or not valor or not data_custo:
                flash("Preencha descricao, categoria, valor e data do custo.", "warning")
            elif registro_id:
                Custo.atualizar(registro_id, descricao, categoria, valor, data_custo)
                flash("Custo atualizado com sucesso.", "success")
            else:
                Custo.criar(descricao, categoria, valor, data_custo)
                flash("Custo cadastrado com sucesso.", "success")

        elif cadastro_tipo == "fornecedor":
            nome = request.form.get("nome", "").strip()
            valor_refeicao = request.form.get("valor_refeicao")
            ativo = 1 if request.form.get("ativo", "1") == "1" else 0

            if not nome or not valor_refeicao:
                flash("Preencha restaurante/fornecedor e valor contratado.", "warning")
            elif registro_id:
                Fornecedor.atualizar(registro_id, nome, valor_refeicao, ativo)
                flash("Restaurante/fornecedor atualizado com sucesso.", "success")
            else:
                Fornecedor.criar(nome, valor_refeicao)
                flash("Restaurante/fornecedor cadastrado com sucesso.", "success")

        else:
            flash("Tipo de cadastro invalido.", "warning")

        return redirect(url_for("cadastros.index"))

    editar_funcionario_id = request.args.get("editar_funcionario")
    editar_custo_id = request.args.get("editar_custo")
    editar_fornecedor_id = request.args.get("editar_fornecedor")
    funcionario_edicao = None
    custo_edicao = None
    fornecedor_edicao = None

    if editar_funcionario_id:
        funcionario_edicao = Funcionario.buscar_por_id(editar_funcionario_id)

    if editar_custo_id:
        custo_edicao = Custo.buscar_por_id(editar_custo_id)

    if editar_fornecedor_id:
        fornecedor_edicao = Fornecedor.buscar_por_id(editar_fornecedor_id)

    return render_template(
        "cadastros.html",
        funcionarios=Funcionario.listar(),
        custos=Custo.listar(),
        fornecedores=Fornecedor.listar(),
        funcionario_edicao=funcionario_edicao,
        custo_edicao=custo_edicao,
        fornecedor_edicao=fornecedor_edicao,
        categorias=["Alimentos", "Bebidas", "Fornecedor", "Transporte", "Outros"],
    )


@cadastro_bp.route("/funcionarios/<int:funcionario_id>/excluir", methods=["POST"])
def excluir_funcionario(funcionario_id):
    funcionario = Funcionario.buscar_por_id(funcionario_id)

    if not funcionario:
        flash("Funcionario nao encontrado.", "warning")
    elif Funcionario.possui_refeicoes(funcionario_id):
        flash("Funcionario possui refeicoes lancadas e nao pode ser excluido.", "warning")
    else:
        Funcionario.excluir(funcionario_id)
        flash("Funcionario excluido com sucesso.", "success")

    return redirect(url_for("cadastros.index"))


@cadastro_bp.route("/custos/<int:custo_id>/excluir", methods=["POST"])
def excluir_custo(custo_id):
    custo = Custo.buscar_por_id(custo_id)

    if not custo:
        flash("Custo nao encontrado.", "warning")
    else:
        Custo.excluir(custo_id)
        flash("Custo excluido com sucesso.", "success")

    return redirect(url_for("cadastros.index"))


@cadastro_bp.route("/fornecedores/<int:fornecedor_id>/excluir", methods=["POST"])
def excluir_fornecedor(fornecedor_id):
    fornecedor = Fornecedor.buscar_por_id(fornecedor_id)

    if not fornecedor:
        flash("Restaurante/fornecedor nao encontrado.", "warning")
    elif Fornecedor.possui_refeicoes(fornecedor_id):
        flash("Restaurante/fornecedor possui lancamentos e nao pode ser excluido.", "warning")
    else:
        Fornecedor.excluir(fornecedor_id)
        flash("Restaurante/fornecedor excluido com sucesso.", "success")

    return redirect(url_for("cadastros.index"))
