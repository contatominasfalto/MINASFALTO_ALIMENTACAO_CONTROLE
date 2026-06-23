import hmac

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import Config

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("usuario_logado"):
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        usuario_ok = hmac.compare_digest(username, Config.LOGIN_USERNAME)
        senha_ok = hmac.compare_digest(password, Config.LOGIN_PASSWORD)

        if usuario_ok and senha_ok:
            session.clear()
            session["usuario_logado"] = username
            flash("Login realizado com sucesso.", "success")
            return redirect(request.args.get("next") or url_for("index"))

        flash("Usuario ou senha invalidos.", "warning")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sessao encerrada com sucesso.", "success")
    return redirect(url_for("auth.login"))
