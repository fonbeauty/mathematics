# Tasks

## 1. Конфиг: `session.fast_length` и `session.fast_addsub_max`

- [ ] 1.1 `trainer/config.py`: добавить поля `fast_length` и `fast_addsub_max` в `SessionConfig` и валидацию в `_load_session` (целые ≥ 1, иначе `ConfigError`) по образцу `table_length`; добавить `session.fast_length: 20` и `session.fast_addsub_max: 200` в `config.yaml`. Проверка: сервис стартует с новым конфигом, а конфиг без `fast_length` или `fast_addsub_max` падает с понятной ошибкой.
- [ ] 1.2 `tests/test_config.py`: тесты — отсутствие `fast_length` или `fast_addsub_max` даёт `ConfigError`; каждый из параметров не-целым или < 1 даёт `ConfigError`; корректный конфиг грузится со всеми значениями. Проверка: `pytest tests/test_config.py -q` зелёный.
- [ ] 1.3 `README.md`: дополнить пример конфига параметрами `session.fast_length` и `session.fast_addsub_max`. Проверка: пример в README совпадает с фактическим `config.yaml`.

## 2. Генератор быстрого счёта

- [ ] 2.1 `trainer/generator.py`: `generate_fast_session(config, rng)` — пулы по design D2 (сложение/вычитание операндов 0–`config.session.fast_addsub_max`, умножение двух множителей 0–12, деление нацело с делителем 1–10 и делимым ≤ 120), гарантия состава по D3 (все четыре операции, ≥1 пример с 0, ≥1 с 1, ≥1 умножение и ≥1 деление с участием 2, 5 или 10), длина из `config.session.fast_length`. Проверка: `pytest tests/test_generator.py -q` зелёный.
- [ ] 2.2 `tests/test_generator.py`: тесты — длина сессии равна `fast_length` и не зависит от других длин; каждый пример соответствует правилам своей операции, включая верхнюю границу `fast_addsub_max` для сложения и вычитания; в сессии есть все четыре действия, пример с 0, пример с 1, умножение и деление с участием 2, 5 или 10; генерация не зависит от `active_level`. Проверка: новые тесты проходят, `pytest tests/test_generator.py -q` зелёный.

## 3. API режима `fast`

- [ ] 3.1 `trainer/app.py`: расширить тип режима до `Literal["multiplication", "fast"] | None`; для `fast` — `generate_fast_session` и `length` из `config.session.fast_length`. Проверка: `pytest tests/test_app.py -q` зелёный.
- [ ] 3.2 `tests/test_app.py`: тесты — `POST /api/session?mode=fast` возвращает `fast_length` примеров по правилам режима; вызов без `mode` по-прежнему даёт обычную сессию (регресс). Проверка: `pytest tests/test_app.py -q` зелёный.

## 4. UI: трёхрежимная панель

- [ ] 4.1 `trainer/static/index.html`: кнопка «Быстрые вычисления» рядом с «Таблица умножения», `renderModeBar` для трёх режимов (в каждом видны кнопки двух остальных), подпись «Быстрые вычисления». Проверка: живая проверка в браузере — переключение во все три режима, fast-сессия из 20 примеров, проверка ответа и итог работают, «Новая сессия» продолжает тот же режим.

## 5. Итоговая проверка

- [ ] 5.1 Прогнать полный набор: `pytest -q` — все тесты зелёные.
- [ ] 5.2 Прогнать `openspec validate add-fast-calculations-mode --strict` — валидация проходит.

## Workflow follow-up

- После реализации и ревью: commit, push, на VPS `git pull` + рестарт `math-trainer.service` (новый `config.yaml` с `fast_length` и `fast_addsub_max` приедет из репо — старый конфиг без этих параметров сервис не поднимет).
- Архивировать change после проверки (`/opsx-archive`).
