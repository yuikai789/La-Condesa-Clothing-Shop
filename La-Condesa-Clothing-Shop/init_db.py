"""Database initialization script"""
import os
from extensions import db
from models import User, Category


def _seed_categories():
    categories = [
        {'name': 'Mujeres', 'description': 'Ropa y accesorios para mujeres'},
        {'name': 'Hombres', 'description': 'Ropa y accesorios para hombres'},
        {'name': 'Niños', 'description': 'Ropa para niños'},
        {'name': 'Accesorios', 'description': 'Bolsos, zapatos y accesorios'},
        {'name': 'Especiales', 'description': 'Ropa para ocasiones especiales'}
    ]

    for cat_data in categories:
        if not Category.query.filter_by(name=cat_data['name']).first():
            db.session.add(Category(
                name=cat_data['name'],
                description=cat_data['description']
            ))


def _seed_admin():
    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@lacondesa.com')
    admin_password = os.environ.get('ADMIN_PASSWORD')

    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(
            name='Administrador',
            email=admin_email,
            phone='5555555555',
            role='administrator',
            is_active=True,
            email_verified=True
        )
        admin.set_password(admin_password or 'Admin123!')
        db.session.add(admin)
    elif admin_password:
        admin.set_password(admin_password)

    return admin_email


def _seed_superuser(app):
    superuser_email = os.environ.get('SUPERUSER_EMAIL')
    superuser_password = os.environ.get('SUPERUSER_PASSWORD')
    if not (superuser_email and superuser_password):
        return

    superuser_name = os.environ.get('SUPERUSER_NAME', 'Superusuario')
    normalized_email = superuser_email.strip().lower()
    superuser = User.query.filter_by(email=normalized_email).first()

    if not superuser:
        superuser = User(
            name=superuser_name,
            email=normalized_email,
            role='superuser',
            is_active=True,
            email_verified=True
        )
        db.session.add(superuser)
    elif superuser.role != 'superuser':
        app.logger.warning(
            'La cuenta %s tenía rol %s; se promueve a superusuario '
            'porque coincide con SUPERUSER_EMAIL.',
            normalized_email, superuser.role)

    superuser.role = 'superuser'
    superuser.set_password(superuser_password)
    superuser.is_active = True
    superuser.email_verified = True


def initialize_database(app):
    """Create tables and seed default data (idempotent)."""
    with app.app_context():
        db.create_all()
        _seed_categories()
        admin_email = _seed_admin()
        _seed_superuser(app)
        db.session.commit()
        return admin_email


def init_database():
    from app import app
    admin_email = initialize_database(app)
    print('Database initialized successfully!')
    print('Admin credentials:')
    print(f'  Email: {admin_email}')
    superuser_email = os.environ.get('SUPERUSER_EMAIL')
    if superuser_email and os.environ.get('SUPERUSER_PASSWORD'):
        print('Superuser credentials:')
        print(f'  Email: {superuser_email.strip().lower()}')


if __name__ == '__main__':
    init_database()
