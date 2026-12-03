from extensions import db
from init_db import initialize_database
from models import Order, Product, User
from tests.helpers import (add_to_cart, checkout, create_customer, create_product,
                           login, png_bytes)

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


def test_existing_account_is_promoted_to_superuser(app, client, monkeypatch):
    with app.app_context():
        existing = User(name='Previo', email=SUPER_EMAIL, role='customer',
                        is_active=True, email_verified=True)
        existing.set_password('Otra123!')
        db.session.add(existing)
        db.session.commit()

    seed_superuser(app, monkeypatch)

    with app.app_context():
        superuser = User.query.filter_by(email=SUPER_EMAIL).first()
        assert superuser.role == 'superuser'

    response = client.post('/auth/login', data={
        'email': SUPER_EMAIL, 'password': SUPER_PASSWORD})
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/admin/dashboard')
    for path in ('/admin/users', '/admin/products', '/admin/orders'):
        assert client.get(path).status_code == 200


def test_superuser_can_view_payment_receipt(app, admin_client, monkeypatch):
    seed_superuser(app, monkeypatch)
    create_product(admin_client, name='Producto Recibo Super')
    create_customer(admin_client, email='recibo-super@test.com')
    product_id = Product.query.filter_by(name='Producto Recibo Super').first().id

    admin_client.post('/auth/logout')
    login(admin_client, 'recibo-super@test.com', 'Cliente123')
    add_to_cart(admin_client, product_id)
    checkout(admin_client)
    order = Order.query.order_by(Order.id.desc()).first()
    admin_client.post(
        f'/customer/orders/{order.id}/upload-receipt',
        data={'receipt': (png_bytes(), 'recibo.png')},
        content_type='multipart/form-data',
    )

    admin_client.post('/auth/logout')
    login(admin_client, SUPER_EMAIL, SUPER_PASSWORD)
    assert admin_client.get(
        f'/customer/orders/{order.id}/receipt').status_code == 200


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
