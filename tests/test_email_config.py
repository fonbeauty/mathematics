import pytest
import yaml

from trainer.config import ConfigError
from trainer.email_config import email_config_path, load_email_config

VALID_CONFIG = """
smtp:
  host: smtp.example.com
  port: 465
  user: parent@example.com
  password: app-password
  sender: parent@example.com
  use_ssl: true
recipients:
  - papa@example.com
  - mama@example.com
"""


def write_email_config(tmp_path, text):
    path = tmp_path / "email-config.yaml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_valid_config_loads(tmp_path):
    config = load_email_config(write_email_config(tmp_path, VALID_CONFIG))

    assert config is not None
    assert config.smtp.host == "smtp.example.com"
    assert config.smtp.port == 465
    assert config.smtp.user == "parent@example.com"
    assert config.smtp.password == "app-password"
    assert config.smtp.sender == "parent@example.com"
    assert config.smtp.use_ssl is True
    assert config.recipients == ("papa@example.com", "mama@example.com")


def test_missing_file_means_not_configured(tmp_path):
    assert load_email_config(str(tmp_path / "absent.yaml")) is None


def test_empty_recipients_means_not_configured(tmp_path):
    path = write_email_config(tmp_path, VALID_CONFIG.replace("  - papa@example.com\n  - mama@example.com\n", ""))

    assert load_email_config(path) is None


def test_broken_yaml_raises(tmp_path):
    path = write_email_config(tmp_path, "smtp: [unclosed")

    with pytest.raises(ConfigError):
        load_email_config(path)


def test_non_dict_raises(tmp_path):
    path = write_email_config(tmp_path, "- just\n- a list\n")

    with pytest.raises(ConfigError):
        load_email_config(path)


def test_missing_smtp_section_raises(tmp_path):
    path = write_email_config(tmp_path, "recipients:\n  - papa@example.com\n")

    with pytest.raises(ConfigError):
        load_email_config(path)


@pytest.mark.parametrize(
    "broken_field",
    [
        "host: ''\n",
        "port: 0\n",
        "port: '465'\n",
        "user: ''\n",
        "password: ''\n",
        "sender: ''\n",
        "use_ssl: 'yes'\n",
    ],
)
def test_broken_smtp_field_raises(tmp_path, broken_field):
    text = VALID_CONFIG.replace("  host: smtp.example.com\n", "  " + broken_field)
    text = text.replace("  port: 465\n", "", 1) if broken_field.startswith("port") else text
    text = text.replace("  use_ssl: true\n", "", 1) if broken_field.startswith("use_ssl") else text
    path = write_email_config(tmp_path, text)

    with pytest.raises(ConfigError):
        load_email_config(path)


def test_non_string_recipient_raises(tmp_path):
    path = write_email_config(tmp_path, VALID_CONFIG.replace("  - papa@example.com", "  - 42"))

    with pytest.raises(ConfigError):
        load_email_config(path)


def test_env_path_override(tmp_path, monkeypatch):
    path = write_email_config(tmp_path, VALID_CONFIG)
    monkeypatch.setenv("TRAINER_EMAIL_CONFIG_PATH", path)

    assert email_config_path() == path
    assert load_email_config(email_config_path()) is not None


def test_yaml_dump_roundtrip(tmp_path):
    path = write_email_config(tmp_path, VALID_CONFIG)
    data = yaml.safe_load(open(path, encoding="utf-8"))

    assert data["smtp"]["use_ssl"] is True
    assert len(data["recipients"]) == 2
