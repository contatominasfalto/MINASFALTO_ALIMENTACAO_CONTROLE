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
        total_funcionarios = Funcionario.count()
        total_refeicoes = Refeicao.count()
        custo_total = Custo.total_geral()
        ultimas_refeicoes = Refeicao.listar(limit=5)

        return render_template(
            "index.html",
            total_funcionarios=total_funcionarios,
            total_refeicoes=total_refeicoes,
            custo_total=custo_total,
            ultimas_refeicoes=ultimas_refeicoes,
        )

    @app.route("/logo.jpg")
    def logo():
        return send_from_directory(app.root_path, "logo.jpg")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
