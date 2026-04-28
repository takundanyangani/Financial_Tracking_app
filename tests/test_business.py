import pytest
from app import create_app, db

@pytest.fixture
def client():
    app = create_app('default')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_business_requires_login(client):
    rv = client.get('/business/', follow_redirects=False)
    assert rv.status_code == 302
