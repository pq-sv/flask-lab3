from datetime import timedelta
from urllib.parse import urlparse, urljoin

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = "lab3-secret-key-for-development"
app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = (
    "Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации."
)
login_manager.login_message_category = "warning"


class User(UserMixin):
    def __init__(self, user_id: str, username: str, password: str):
        self.id = user_id
        self.username = username
        self.password = password


USERS = {
    "user": User(user_id="1", username="user", password="qwerty"),
}


@login_manager.user_loader
def load_user(user_id: str):
    for user in USERS.values():
        if user.id == user_id:
            return user
    return None


def is_safe_url(target: str | None) -> bool:
    """Checks that redirect target belongs to the same host."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in {"http", "https"} and ref_url.netloc == test_url.netloc


@app.route("/")
def index():
    return render_template("index.html", title="Главная")


@app.route("/counter/")
def counter():
    session["counter_visits"] = session.get("counter_visits", 0) + 1
    return render_template(
        "counter.html",
        title="Счётчик посещений",
        visits=session["counter_visits"],
    )


@app.route("/login/", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        next_page = request.args.get("next")
        if is_safe_url(next_page):
            return redirect(next_page)
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        next_page = request.form.get("next") or request.args.get("next")

        user = USERS.get(username)
        if user is not None and user.password == password:
            login_user(user, remember=remember)
            flash("Вы успешно вошли в систему.", "success")
            if is_safe_url(next_page):
                return redirect(next_page)
            return redirect(url_for("index"))

        flash("Неверно введён логин или пароль.", "danger")

    return render_template(
        "login.html",
        title="Вход",
        next_page=request.args.get("next", ""),
    )


@app.route("/logout/")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("index"))


@app.route("/secret/")
@login_required
def secret():
    return render_template("secret.html", title="Секретная страница")


if __name__ == "__main__":
    app.run(debug=True)
