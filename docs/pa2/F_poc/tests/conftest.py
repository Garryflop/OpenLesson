import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import poc_lib  # noqa: E402

poc_lib.bootstrap()

import httpx  # noqa: E402
import pytest  # noqa: E402

import app.models  # noqa: E402,F401  (registers the tables)
from app.config import settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    saved = (settings.ai_enabled, settings.ai_provider, settings.ai_model)
    with SessionLocal() as session:
        yield session
    settings.ai_enabled, settings.ai_provider, settings.ai_model = saved


@pytest.fixture
def sets():
    return {s["set_id"]: s for s in poc_lib.load_sets()}


@pytest.fixture
def mock_llm(monkeypatch):
    """Route every request of the AI service to ``handler`` instead of a real server."""

    def install(handler):
        real = httpx.Client
        monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))

    return install
