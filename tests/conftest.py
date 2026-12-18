"""测试配置：需要真实 Postgres 的测试通过 DATABASE_URL 显式启用。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def database_url() -> str:
    url = __import__("os").environ.get("DATABASE_URL", "")
    if not url:
        pytest.skip("DATABASE_URL 未配置，跳过数据库集成测试")
    return url
