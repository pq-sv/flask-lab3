import re

import pytest

from app import app as flask_app


@pytest.fixture()
def app():
    flask_app.config.update(TESTING=True)
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def html(response):
    return response.get_data(as_text=True)


def login(client, username="user", password="qwerty", remember=False, next_page=""):
    data = {
        "username": username,
        "password": password,
        "next": next_page,
    }
    if remember:
        data["remember"] = "on"
    return client.post(f"/login/{('?next=' + next_page) if next_page else ''}", data=data)


def login_follow(client, username="user", password="qwerty", remember=False, next_page=""):
    data = {
        "username": username,
        "password": password,
        "next": next_page,
    }
    if remember:
        data["remember"] = "on"
    return client.post(f"/login/{('?next=' + next_page) if next_page else ''}", data=data, follow_redirects=True)


def test_index_page_is_available_and_contains_main_links(client):
    response = client.get("/")

    assert response.status_code == 200
    page = html(response)
    assert "Главная страница" in page
    assert "Счётчик посещений" in page
    assert "Войти" in page


def test_counter_first_visit_outputs_one(client):
    response = client.get("/counter/")

    assert response.status_code == 200
    page = html(response)
    assert "Счётчик посещений" in page
    assert re.search(r'data-testid="counter-value"[^>]*>\s*1\s*<', page)


def test_counter_increases_for_same_client(client):
    client.get("/counter/")
    response = client.get("/counter/")

    assert response.status_code == 200
    assert re.search(r'data-testid="counter-value"[^>]*>\s*2\s*<', html(response))


def test_counter_has_separate_values_for_different_clients(app, client):
    client.get("/counter/")
    second_response_for_first_client = client.get("/counter/")

    with app.test_client() as second_client:
        first_response_for_second_client = second_client.get("/counter/")

    assert re.search(r'data-testid="counter-value"[^>]*>\s*2\s*<', html(second_response_for_first_client))
    assert re.search(r'data-testid="counter-value"[^>]*>\s*1\s*<', html(first_response_for_second_client))


def test_login_page_contains_form_fields_and_remember_checkbox(client):
    response = client.get("/login/")

    assert response.status_code == 200
    page = html(response)
    assert 'name="username"' in page
    assert 'name="password"' in page
    assert 'name="remember"' in page
    assert "Запомнить меня" in page


def test_successful_login_redirects_to_index_and_shows_success_message(client):
    response = login_follow(client)

    assert response.status_code == 200
    page = html(response)
    assert "Главная страница" in page
    assert "Вы успешно вошли в систему." in page
    assert "Пользователь: user" in page


def test_successful_login_without_follow_redirects_returns_redirect_to_index(client):
    response = login(client)

    assert response.status_code == 302
    assert response.location.endswith("/")


def test_failed_login_stays_on_login_page_and_shows_error(client):
    response = login_follow(client, password="wrong-password")

    assert response.status_code == 200
    page = html(response)
    assert "Вход" in page
    assert "Неверно введён логин или пароль." in page
    assert "Пользователь: user" not in page


def test_authenticated_user_can_open_secret_page(client):
    login_follow(client)
    response = client.get("/secret/")

    assert response.status_code == 200
    page = html(response)
    assert "Секретная страница" in page
    assert "Добро пожаловать, user!" in page


def test_anonymous_user_redirects_to_login_when_opening_secret_page(client):
    response = client.get("/secret/")

    assert response.status_code == 302
    assert "/login/" in response.location
    assert "next=%2Fsecret%2F" in response.location or "next=/secret/" in response.location


def test_anonymous_user_sees_auth_required_message_after_redirect(client):
    response = client.get("/secret/", follow_redirects=True)

    assert response.status_code == 200
    page = html(response)
    assert "Вход" in page
    assert "Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации." in page


def test_login_after_secret_redirect_automatically_opens_secret_page(client):
    client.get("/secret/", follow_redirects=True)
    response = login_follow(client, next_page="/secret/")

    assert response.status_code == 200
    page = html(response)
    assert "Секретная страница" in page
    assert "Добро пожаловать, user!" in page


def test_login_after_secret_redirect_without_follow_redirects_points_to_secret_page(client):
    response = login(client, next_page="/secret/")

    assert response.status_code == 302
    assert response.location.endswith("/secret/")


def test_remember_me_sets_remember_token_cookie_with_expiration(client):
    response = login(client, remember=True)

    set_cookie_headers = response.headers.getlist("Set-Cookie")
    remember_cookie = next((header for header in set_cookie_headers if header.startswith("remember_token=")), "")

    assert remember_cookie
    assert "Expires=" in remember_cookie
    assert "HttpOnly" in remember_cookie


def test_login_without_remember_me_does_not_set_remember_token_cookie(client):
    response = login(client, remember=False)

    set_cookie_headers = response.headers.getlist("Set-Cookie")

    assert not any(header.startswith("remember_token=") for header in set_cookie_headers)


def test_anonymous_navbar_shows_login_and_hides_secret_and_logout(client):
    response = client.get("/")
    page = html(response)

    assert 'data-testid="nav-login"' in page
    assert 'data-testid="nav-secret"' not in page
    assert 'data-testid="nav-logout"' not in page


def test_authenticated_navbar_shows_secret_and_logout_and_hides_login(client):
    login_follow(client)
    response = client.get("/")
    page = html(response)

    assert 'data-testid="nav-secret"' in page
    assert 'data-testid="nav-logout"' in page
    assert 'data-testid="nav-login"' not in page


def test_logout_ends_user_session_and_hides_secret_link(client):
    login_follow(client)
    response = client.get("/logout/", follow_redirects=True)

    assert response.status_code == 200
    page = html(response)
    assert "Вы вышли из системы." in page
    assert 'data-testid="nav-login"' in page
    assert 'data-testid="nav-secret"' not in page


def test_authenticated_user_opening_login_page_is_redirected_to_index(client):
    login_follow(client)
    response = client.get("/login/")

    assert response.status_code == 302
    assert response.location.endswith("/")
