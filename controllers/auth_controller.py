import hashlib
import hmac
from pathlib import Path

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from dotenv import dotenv_values

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if sessao_autenticada():
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        login_username, login_password = obter_credenciais()

        usuario_ok = hmac.compare_digest(username, login_username)
        senha_ok = hmac.compare_digest(password, login_password)

        if usuario_ok and senha_ok:
            session.clear()
            session["usuario_logado"] = username
            session["auth_signature"] = assinatura_credenciais(login_username, login_password)
            flash("Login realizado com sucesso.", "success")
            return redirect(request.args.get("next") or url_for("index"))

        flash("Usuario ou senha invalidos.", "warning")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sessao encerrada com sucesso.", "success")
    return redirect(url_for("auth.login"))


def sessao_autenticada():
    if not session.get("usuario_logado"):
        return False

    username, password = obter_credenciais()
    assinatura_atual = assinatura_credenciais(username, password)
    return hmac.compare_digest(session.get("auth_signature", ""), assinatura_atual)


def obter_credenciais():
    env_path = Path(__file__).resolve().parent.parent / ".env"
    values = dotenv_values(env_path)
    username = values.get("USERNAME") or "admin"
    password = values.get("PASSWORD_SALT") or ""
    return username, password


def assinatura_credenciais(username, password):
    payload = f"{username}:{password}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
