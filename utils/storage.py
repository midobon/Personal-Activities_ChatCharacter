import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WARNINGS_FILE = DATA_DIR / "warnings.json"

DATA_DIR.mkdir(exist_ok=True)


def _load() -> dict:
    if not WARNINGS_FILE.exists():
        return {}
    with open(WARNINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict) -> None:
    with open(WARNINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_warning(guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
    """警告を追加し、その警告の件数(index含む合計数)を返す。"""
    data = _load()
    guild_key = str(guild_id)
    user_key = str(user_id)
    data.setdefault(guild_key, {}).setdefault(user_key, [])
    data[guild_key][user_key].append({"moderator_id": moderator_id, "reason": reason})
    _save(data)
    return len(data[guild_key][user_key])


def get_warnings(guild_id: int, user_id: int) -> list:
    data = _load()
    return data.get(str(guild_id), {}).get(str(user_id), [])


def remove_warning(guild_id: int, user_id: int, index: int) -> bool:
    """1始まりのindexで指定した警告を削除する。成功したらTrue。"""
    data = _load()
    guild_key = str(guild_id)
    user_key = str(user_id)
    warnings = data.get(guild_key, {}).get(user_key, [])
    if index < 1 or index > len(warnings):
        return False
    warnings.pop(index - 1)
    _save(data)
    return True


def clear_warnings(guild_id: int, user_id: int) -> None:
    data = _load()
    guild_key = str(guild_id)
    user_key = str(user_id)
    if guild_key in data and user_key in data[guild_key]:
        data[guild_key][user_key] = []
        _save(data)
