# Математический тренажёр

Сайт-тренажёр устного счёта для ребёнка: сессии из простых арифметических примеров
(четыре действия с натуральными числами), мгновенная проверка каждого ответа и итог
в конце сессии. Без регистрации и хранения данных.

Два режима на одной странице: обычная сессия начинается сразу при открытии страницы,
режим переключается кнопками внизу страницы («Таблица умножения» / «Основной режим»).
В режиме таблицы генерируются произведения двух множителей от 2 до 9; пары множителей
в одной сессии не повторяются.

## Запуск

```bash
# зависимости (Windows, venv уже создан)
.venv\Scripts\python -m pip install -r requirements.txt

# сервер
.venv\Scripts\python -m uvicorn trainer.app:app --host 0.0.0.0 --port 8000
```

Страница тренажёра: `http://<адрес-сервера>:8000/`

## Конфиг

Сложность и формат сессии задаются `config.yaml` в корне проекта
(путь можно переопределить переменной окружения `TRAINER_CONFIG_PATH`).
После правки конфига нужен перезапуск сервера.

```yaml
session:
  length: 15            # примеров в обычной сессии
  table_length: 15      # примеров в сессии таблицы умножения
  fast_length: 20       # примеров в сессии быстрых вычислений
  fast_addsub_max: 200  # верхняя граница чисел в сложении и вычитании быстрых вычислений
levels:
  easy:                 # имя уровня — произвольное
    operations: ["+", "-"]   # допустимы + - * /
    min_operand: 10          # нижняя граница операндов
    max_operand: 99          # верхняя граница операндов
  normal:
    operations: ["+", "-", "*", "/"]
    min_operand: 2
    max_operand: 1000
active_level: easy       # какой уровень активен
```

Гарантии генерации: вычитание без отрицательного результата,
деление только нацело с делителем больше 1.

### Как править конфиг

**Способ 1 — прямо на сервере** (быстрая подстройка):
```bash
nano /opt/math-trainer/config.yaml    # Ctrl+O — сохранить, Ctrl+X — выйти
sudo systemctl restart math-trainer
```

**Способ 2 — через git** (репозиторий остаётся источником правды):
```bash
# локально: правим config.yaml, коммитим и пушим
# на сервере:
cd /opt/math-trainer && git pull
sudo systemctl restart math-trainer
```

После любой правки перезапуск обязателен — конфиг читается при старте.
Проверка, что новый уровень применился:
```bash
curl -s -X POST http://<адрес-сервера>:8000/api/session
```

## Структура

```
config.yaml              # сложность и длина сессии
trainer/
  config.py              # загрузка и валидация конфига (fail-fast при старте)
  generator.py           # генерация примеров: обычный режим и таблица умножения
  app.py                 # FastAPI: POST /api/session?mode=..., GET /
  static/index.html      # страница тренажёра (проверка ответов — на клиенте)
tests/                   # pytest: конфиг, генератор, API
requirements.txt         # зафиксированные зависимости
```

## Тесты

```bash
.venv\Scripts\python -m pytest -q
```

## Развёртывание на VPS

VPS: <адрес-сервера>, рядом уже работает Foundry VTT на порту 30000 — тренажёр ставится
рядом, напрямую на порту 8000, без nginx и HTTPS. Способ доставки кода — git.

```bash
# 1. Код на сервере
git clone <url-репозитория> /opt/math-trainer
cd /opt/math-trainer

# 2. Окружение
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 3. Проверить, что порт 8000 свободен (Foundry занял 30000, 8000 должен молчать)
ss -tlnp | grep :8000 || echo "порт 8000 свободен"

# 4. Сервис
cp deploy/math-trainer.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now math-trainer
systemctl status math-trainer        # должно быть active (running)

# 5. Firewall (если активен ufw)
ufw allow 8000/tcp
```

Проверка снаружи: `curl http://<адрес-сервера>:8000/` → 200, страница открывается в браузере.

## Обновление на сервере

```bash
# 1. Забрать код и конфиг (config.yaml — часть репо, приезжает вместе с кодом)
cd /opt/math-trainer && git pull

# 2. Перезапустить сервис — рестарт обязателен: конфиг читается при старте,
#    обязательные параметры (например session.table_length) проверяются при запуске
systemctl restart math-trainer

# 3. Проверить
systemctl status math-trainer                # должно быть active (running)
curl -s http://127.0.0.1:8000/ -o /dev/null -w "%{http_code}\n"   # 200
```

Если сервис не поднялся (например, конфиг не прошёл валидацию при старте) — смотреть
журнал: `journalctl -u math-trainer -n 20`.

См. также `openspec/changes/archive/2026-12-21-deploy-vps/design.md` (решения D1–D4).
