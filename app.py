import json

from flask import Flask, redirect, render_template, request, send_from_directory, session, url_for
from flask_session import Session

from config import Config
from controllers.auth_controller import auth_bp, sessao_autenticada
from controllers.cadastro_controller import cadastro_bp
from controllers.refeicao_controller import refeicao_bp
from controllers.relatorio_controller import relatorio_bp
from database import init_database
from models.custo import Custo
from models.funcionario import Funcionario
from models.refeicao import Refeicao


def formatar_moeda(valor):
    numero = float(valor or 0)
    return f"R$ {numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_inteiro(valor):
    return f"{int(float(valor or 0)):,}".replace(",", ".")


def calcular_variacao(atual, anterior):
    atual = float(atual or 0)
    anterior = float(anterior or 0)
    if anterior == 0:
        return None if atual else 0
    return ((atual - anterior) / anterior) * 100


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    Session(app)
    init_database()
    app.add_template_filter(formatar_moeda, "moeda")
    app.add_template_filter(formatar_inteiro, "inteiro")

    app.register_blueprint(auth_bp)
    app.register_blueprint(cadastro_bp)
    app.register_blueprint(refeicao_bp)
    app.register_blueprint(relatorio_bp)

    @app.before_request
    def exigir_login():
        rotas_livres = {"auth.login", "static", "logo"}

        if request.endpoint in rotas_livres:
            return None

        if not sessao_autenticada():
            session.clear()
            next_url = request.full_path if request.query_string else request.path
            return redirect(url_for("auth.login", next=next_url))

        return None

    @app.route("/")
    def index():
        estatisticas = Refeicao.estatisticas_dashboard()
        custos_extras = Custo.estatisticas_dashboard()
        evolucao = estatisticas["evolucao"]
        chart_data = {
            "labels": [item["nome"] for item in evolucao],
            "values": [float(item["total"] or 0) for item in evolucao],
            "mode": "currency",
        }

        return render_template(
            "index.html",
            funcionarios_ativos=Funcionario.count(apenas_ativos=True),
            estatisticas=estatisticas,
            custos_extras=custos_extras,
            custo_operacional=float(estatisticas["custo"] or 0) + float(custos_extras["total"] or 0),
            variacao_alimentacoes=calcular_variacao(
                estatisticas["alimentacoes_mes"],
                estatisticas["alimentacoes_mes_anterior"],
            ),
            variacao_custo=calcular_variacao(
                estatisticas["custo_mes"],
                estatisticas["custo_mes_anterior"],
            ),
            dashboard_chart_data=json.dumps(chart_data),
            ultimas_refeicoes=Refeicao.listar(limit=5),
        )

    @app.route("/logo.jpg")
    def logo():
        return send_from_directory(app.root_path, "logo.jpg")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
