import json
from pathlib import Path

from config import COMMAND_ENABLED

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SETTINGS_FILE = DATA_DIR / "command_settings.json"

DATA_DIR.mkdir(exist_ok=True)

# サーバー管理者がON/OFFを切り替えられるモデレーションコマンド一覧。
TOGGLEABLE_COMMANDS = (
    "purge",
    "warn",
    "warnings",
    "unwarn",
    "clearwarnings",
    "timeout",
    "untimeout",
    "slowmode",
)


def _load() -> dict:
    if not SETTINGS_FILE.exists():
        return {}
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict) -> None:
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_command_enabled(guild_id: int, command_name: str) -> bool:
    """config.py が絶対的なマスタースイッチ。config.py で False にしたコマンドは
    サーバー側の /commandtoggle でも有効化できない。config.py が True の場合のみ、
    サーバーごとの個別設定(/commandtoggle)で無効化できる。"""
    if not COMMAND_ENABLED.get(command_name, True):
        return False
    data = _load()
    return data.get(str(guild_id), {}).get(command_name, True)


def set_command_enabled(guild_id: int, command_name: str, enabled: bool) -> None:
    data = _load()
    guild_key = str(guild_id)
    data.setdefault(guild_key, {})[command_name] = enabled
    _save(data)


def get_all_settings(guild_id: int) -> dict:
    """このサーバーにおける全対象コマンドの有効状態を返す。
    is_command_enabled と同じ優先順位(config.pyのFalseが絶対)を適用する。"""
    return {name: is_command_enabled(guild_id, name) for name in TOGGLEABLE_COMMANDS}
