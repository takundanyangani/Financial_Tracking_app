import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db  # noqa: E402
from app.security import reset_rate_limits  # noqa: E402


@pytest.fixture
def app():
    flask_app = create_app('testing')  # in-memory SQLite, CSRF off unless a test turns it on
    reset_rate_limits()
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def other_client(app):
    return app.test_client()
