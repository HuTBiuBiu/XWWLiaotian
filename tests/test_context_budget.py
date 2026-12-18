"""上下文预算自动裁剪：保留最近轮且不超预算。"""
from __future__ import annotations

from services.chat_service import trim_history


def test_trim_by_rounds():
    history = [{"role": "user", "content": str(i)} for i in range(30)]
    kept = trim_history(history, budget=100000, rounds=6)
    assert kept == history[-12:]


def test_trim_by_budget():
    history = [{"role": "user", "content": "x" * 300} for i in range(20)]
    kept = trim_history(history, budget=1000, rounds=100)
    assert sum(len(h["content"]) for h in kept) <= 1000
    assert kept[-1] == history[-1]
