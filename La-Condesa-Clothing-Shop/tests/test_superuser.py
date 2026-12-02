from extensions import db
from init_db import initialize_database
from models import User

SUPER_EMAIL = 'superuser@test.com'
SUPER_PASSWORD = 'Super123!'


def seed_superuser(app, monkeypatch):
    monkeypatch.setenv('SUPERUSER_EMAIL', SUPER_EMAIL)
    monkeypatch.setenv('SUPERUSER_PASSWORD', SUPER_PASSWORD)
    monkeypatch.setenv('SUPERUSER_NAME', 'Super Usuario')
    with app.app_context():
        initialize_database(app)


def test_superuser_seeded_and_reaches_admin_panel(app, client, monkeypatch):
    seed_superuser(app, monkeypatch)

    with app.app_context():
        superuser = User.query.filter_by(email=SUPER_EMAIL).first()
        assert superuser is not None
        assert superuser.role == 'superuser'

    response = client.post('/auth/login', data={
        'email': SUPER_EMAIL, 'password': SUPER_PASSWORD})
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/admin/dashboard')
    assert client.get('/admin/dashboard').status_code == 200
    assert client.get('/admin/users').status_code == 200


def test_admin_cannot_see_or_create_superusers(app, admin_client, monkeypatch):
    seed_superuser(app, monkeypatch)

    page = admin_client.get('/admin/users').get_data(as_text=True)
    assert SUPER_EMAIL not in page

    admin_client.post('/admin/users', data={
        'name': 'Intruso',
        'email': 'intruso@test.com',
        'password': 'Clave123',
        'phone': '5551234567',
        'role': 'superuser',
    })

    with app.app_context():
        assert User.query.filter_by(email='intruso@test.com').first() is None


def test_admin_cannot_delete_superuser(app, admin_client, monkeypatch):
    seed_superuser(app, monkeypatch)

    with app.app_context():
        superuser_id = User.query.filter_by(email=SUPER_EMAIL).first().id

    admin_client.post(f'/admin/users/{superuser_id}/delete')

    with app.app_context():
        assert db.session.get(User, superuser_id) is not None
