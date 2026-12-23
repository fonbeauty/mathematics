"""Загрузка и валидация конфига отправки результатов почтой.

Файл email-config.yaml опционален: без него отправка просто не настроена
(сервис работает как раньше), а вот испорченный файл — ошибка конфигурации.
"""

import os
from dataclasses import dataclass

import yaml

from trainer.config import ConfigError

DEFAULT_EMAIL_CONFIG_PATH = "email-config.yaml"
EMAIL_CONFIG_PATH_ENV_VAR = "TRAINER_EMAIL_CONFIG_PATH"


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    user: str
    password: str
    sender: str
    use_ssl: bool


@dataclass(frozen=True)
class EmailConfig:
    smtp: SmtpConfig
    recipients: tuple[str, ...]


def email_config_path() -> str:
    return os.environ.get(EMAIL_CONFIG_PATH_ENV_VAR, DEFAULT_EMAIL_CONFIG_PATH)


def load_email_config(path: str) -> EmailConfig | None:
    try:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
    except FileNotFoundError:
        return None
    except yaml.YAMLError as e:
        raise ConfigError(f"Конфиг {path} не является корректным YAML: {e}") from e
    except OSError as e:
        raise ConfigError(f"Конфиг {path} не удалось прочитать: {e}") from e

    if not isinstance(raw, dict):
        raise ConfigError(f"Конфиг {path} должен быть словарём с ключами smtp и recipients")

    smtp = _load_smtp(raw.get("smtp"), path)
    recipients = _load_recipients(raw.get("recipients"), path)
    if not recipients:
        return None
    return EmailConfig(smtp=smtp, recipients=recipients)


def _load_smtp(raw, path: str) -> SmtpConfig:
    if not isinstance(raw, dict):
        raise ConfigError(
            f"Конфиг {path}: секция smtp должна быть словарём с ключами "
            "host, port, user, password, sender, use_ssl"
        )
    host = raw.get("host")
    if not isinstance(host, str) or not host.strip():
        raise ConfigError(f"Конфиг {path}: smtp.host должен быть непустой строкой, получено {host!r}")
    port = raw.get("port")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ConfigError(f"Конфиг {path}: smtp.port должен быть целым числом 1..65535, получено {port!r}")
    user = raw.get("user")
    if not isinstance(user, str) or not user.strip():
        raise ConfigError(f"Конфиг {path}: smtp.user должен быть непустой строкой, получено {user!r}")
    password = raw.get("password")
    if not isinstance(password, str) or not password:
        raise ConfigError(f"Конфиг {path}: smtp.password должен быть непустой строкой, получено {password!r}")
    sender = raw.get("sender")
    if not isinstance(sender, str) or not sender.strip():
        raise ConfigError(f"Конфиг {path}: smtp.sender должен быть непустой строкой, получено {sender!r}")
    use_ssl = raw.get("use_ssl")
    if not isinstance(use_ssl, bool):
        raise ConfigError(f"Конфиг {path}: smtp.use_ssl должен быть true или false, получено {use_ssl!r}")
    return SmtpConfig(
        host=host.strip(),
        port=port,
        user=user.strip(),
        password=password,
        sender=sender.strip(),
        use_ssl=use_ssl,
    )


def _load_recipients(raw, path: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ConfigError(f"Конфиг {path}: recipients должен быть списком адресов, получено {raw!r}")
    recipients = []
    for address in raw:
        if not isinstance(address, str) or not address.strip():
            raise ConfigError(f"Конфиг {path}: recipients должен содержать непустые адреса, получено {address!r}")
        recipients.append(address.strip())
    return tuple(recipients)
