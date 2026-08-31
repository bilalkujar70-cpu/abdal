# -*- coding: utf-8 -*-
"""Runtime loader for the modular Telegram bot.
All feature modules are executed in one shared namespace so existing
function/global references remain compatible while bot.py stays tiny.
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent
_MODULES = [
    "config.py",
    "core_bootstrap.py",
    "data_and_maps.py",
    "admin_users.py",
    "skin_tools.py",
    "telegram_ui.py",
    "rewards.py",
    "stars.py",
    "long_subscriptions.py",
    "handlers.py",
    "entrypoint.py",
]

_globals = globals()
for _name in _MODULES:
    _path = BASE / _name
    _source = _path.read_text(encoding="utf-8")
    exec(compile(_source, str(_path), "exec"), _globals, _globals)

__all__ = ["main"]
