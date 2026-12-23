# Tasks

## 1. Конфигурация email-отправки

- [x] 1.1 `trainer/email_config.py`: dataclasses `SmtpConfig` (host, port, user, password, sender, use_ssl) и `EmailConfig` (smtp, recipients), `email_config_path()` с env-переопределением `TRAINER_EMAIL_CONFIG_PATH`, `load_email_config(path)` — файла нет → `None`, есть, но битый/без получателей → `ConfigError`; проверить тестами
- [x] 1.2 `tests/test_email_config.py`: валидный файл, отсутствие файла → `None`, битый YAML → `ConfigError`, пустой список получателей → `ConfigError`, env-путь через monkeypatch

## 2. Сборка и отправка письма

- [x] 2.1 `trainer/mailer.py`: сборка текста письма (тема «Результаты тренажёра — <имя>», тело: имя, режим, «N из M верно», строка на каждый пример: выражение, ответ ребёнка, правильный ответ, верно/неверно; итог по details, не по payload-счёту); проверить тестами
- [x] 2.2 `trainer/mailer.py`: отправка через `smtplib` — `SMTP_SSL` при `use_ssl: true`, иначе `SMTP`+`STARTTLS`, login user/password, все получатели, таймаут 30 сек; проверить тестами
- [x] 2.3 `tests/test_mailer.py`: текст письма с именем и без особенностей, раскладка по каждому примеру, monkeypatch SMTP-класса — адресаты, тема, TLS-ветка

## 3. Эндпоинт POST /api/results

- [x] 3.1 `trainer/app.py`: pydantic-модель payload (name обязательное, mode, details[{text, answered, expected, ok}]), вызов mailer; 200 `{status: "sent"}`, 503 «отправка не настроена» при отсутствии email-config.yaml, 502 с русским сообщением при сбое SMTP; проверить тестами
- [x] 3.2 `tests/test_app.py`: успешная отправка (mailer замокан, payload проверен), 503 без конфига, 422 при пустом имени и кривом payload, 502 при сбое SMTP (monkeypatch исключение)

## 4. Клиентская страница

- [x] 4.1 `trainer/static/index.html`: обязательное поле «Имя» сверху карточки — localStorage при вводе, автоподстановка при загрузке, пустое имя → кнопка «Проверить» не активна + красное предупреждение «Заполни имя», ввод активирует кнопку; проверить в браузере
- [x] 4.2 `trainer/static/index.html`: лог ответов в памяти JS — в проверке ответа добавляется {text, answered, expected, ok}, очищается при старте новой сессии; проверить в браузере
- [x] 4.3 `trainer/static/index.html`: при показе итога автопост `POST /api/results` (name, mode, details) и строка статуса на итоговом экране («Результаты отправлены» / текст причины из ответа сервера); сбой не мешает новой сессии; проверить в браузере

## 5. Репозиторий и документация

- [x] 5.1 `.gitignore`: `email-config.yaml` в секции «Разное»; проверить `git check-ignore email-config.yaml`
- [x] 5.2 `README.md`: раздел «Отправка результатов почтой» — структура `email-config.yaml` (smtp + recipients), пароль приложения провайдера, создание файла на VPS вручную, поведение «не настроено»; сверить описанное с кодом

## 6. Верификация

- [x] 6.1 `pytest -q` — весь набор зелёный (19 существующих + новые)
- [x] 6.2 `openspec validate add-email-results --strict` — без ошибок

## 7. HTML-оформление письма (добавлено 2026-12-23 по запросу: раскладка таблицей, верные строки зелёным, ошибочные красным)

- [x] 7.1 `trainer/mailer.py`: `build_email_html` — раскладка таблицей, строки верных примеров зелёным (`#27ae60`), ошибочных красным (`#e74c3c`), экранирование имени и данных примеров; отправка multipart/alternative — HTML основное тело, прежний текст запасным; обновить design.md D4; проверить тестами
- [x] 7.2 `tests/test_mailer.py` и `tests/test_app.py`: таблица и цвета в HTML, экранирование, multipart-структура письма, аргумент HTML доходит от эндпоинта; `pytest -q` весь набор зелёный

## Workflow follow-up

- Архивировать change после удовлетворения требований проверки (синхронизация дельт с главными спеками — отдельным шагом, как в прошлых изменениях).
- Доставить на VPS: commit+push → git pull → создать `email-config.yaml` на сервере вручную → рестарт `math-trainer.service` → живая сессия в браузере проверяет письмо.
