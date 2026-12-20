# Tasks

## 1. Файлы развёртывания в репозитории

- [x] 1.1 Создать `deploy/math-trainer.service` (systemd-юнит: uvicorn из `/opt/math-trainer/.venv`, WorkingDirectory=/opt/math-trainer, `--host 0.0.0.0 --port 8000`, Restart=always, After=network.target); проверить чтением файла и `systemd-analyze verify`, если утилита доступна локально, иначе — визуальной проверкой синтаксиса
- [x] 1.2 Обновить раздел «Развёртывание» в README.md: точные шаги установки на VPS из задач группы 2; проверить, что шаги описывают ровно те файлы и пути, которые реально создаются

## 2. Установка на VPS (выполняется по SSH пользователем или при предоставленном доступе)

- [x] 2.1 Скопировать проект на VPS через git-репозиторий в `/opt/math-trainer/` (git clone, для обновлений — git pull), создать venv, установить `requirements.txt`; проверить: `python -m uvicorn --version` в venv на VPS выполняется
- [x] 2.2 Проверить, что порт 8000 свободен (`ss -tlnp | grep 8000`), при занятости согласовать другой порт и поправить юнит; проверить команду до правки юнита
- [x] 2.3 Установить юнит (`cp deploy/math-trainer.service /etc/systemd/system/`, `systemctl daemon-reload`, `systemctl enable --now math-trainer`); проверить: `systemctl status math-trainer` — active (running)
- [x] 2.4 Открыть порт 8000 в firewall, если он активен; проверить снаружи: `curl -s -o /dev/null -w "%{http_code}" http://171.22.180.180:8000/` возвращает 200 (выполняется с локальной машины)

## 3. Проверка результата

- [x] 3.1 Открыть `http://171.22.180.180:8000/` в браузере и пройти сессию целиком; проверить: страница отдаётся, примеры соответствуют конфигу на VPS, итог показывается
- [x] 3.2 Проверить автозапуск: перезагрузить VPS (`sudo reboot`), убедиться, что сервис поднялся сам и сайт доступен; проверить `systemctl status math-trainer` после загрузки — active

## Workflow follow-up

- Архивировать change после подтверждения работающего деплоя.
