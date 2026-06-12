# Лабораторная работа №3 — Flask, session и Flask-Login

## Функциональность

- `/` — главная страница.
- `/counter/` — счётчик посещений страницы через `session`.
- `/login/` — форма входа с логином, паролем и чекбоксом «Запомнить меня».
- `/logout/` — выход из аккаунта.
- `/secret/` — секретная страница, доступная только после входа.

## Данные пользователя

```text
login: user
password: qwerty
```

## Локальный запуск

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest tests/
python app.py
```

После запуска приложение доступно по адресу:

```text
http://127.0.0.1:5000/
```

## Тесты

Тесты находятся в папке:

```text
tests/
```

Запуск тестов:

```bash
python -m pytest tests/
```

Всего тестов: 19.

## Деплой

Для деплоя можно использовать PythonAnywhere или другой хостинг, поддерживающий Flask.

Команда запуска для gunicorn:

```bash
gunicorn app:app
```
