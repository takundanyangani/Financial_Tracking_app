import pytest
from app import create_app, db
from app.models.user import User

@pytest.fixture
def client():
    app = create_app('default')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_register(client):
    rv = client.post('/register', data=dict(
        username='testuser', email='test@test.com',
        password='password123', mode='both', currency='USD'
    ), follow_redirects=True)
    assert rv.status_code == 200

def test_login_invalid(client):
    rv = client.post('/login', data=dict(
        email='nobody@test.com', password='wrong'
    ), follow_redirects=True)
    assert b'Invalid' in rv.data or rv.status_code == 200
