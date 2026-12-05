import logging
import os

from flask import Flask, render_template, session, request, redirect, url_for, flash
from flask_login import current_user, logout_user
from flask_wtf.csrf import CSRFError

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from config import config
from extensions import db, login_manager, migrate, mail, csrf, limiter

login_manager.login_view = 'auth.login'
login_manager.login_message = 'Por favor inicia sesión para acceder a esta página.'

def create_app(config_name=None):
    config_name = config_name or os.environ.get('FLASK_ENV', 'default')
    if config_name not in config:
        config_name = 'default'

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from services.email_service import email_service
    email_service.init_app(app)

    from init_db import initialize_database
    if app.config.get('DEBUG'):
        try:
            initialize_database(app)
        except Exception:
            logging.getLogger(__name__).warning(
                "No se pudo inicializar la base de datos automáticamente", exc_info=True
            )
    else:
        with app.app_context():
            db.session.execute(db.text('SELECT 1'))
            db.session.rollback()

    from routes.public import public_bp
    from routes.auth import auth_bp
    from routes.customer import customer_bp
    from routes.employee import employee_bp
    from routes.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(customer_bp, url_prefix='/customer')
    app.register_blueprint(employee_bp, url_prefix='/employee')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    from models import User
    from utils.sessions import track_session_activity, session_is_valid, set_session_auth_mark

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.before_request
    def enforce_session_validity():
        if current_user.is_authenticated:
            if not current_user.is_active or not session_is_valid(current_user):
                logout_user()
                session.clear()
                flash('Tu sesión ya no es válida. Inicia sesión de nuevo.', 'warning')
                return redirect(url_for('auth.login'))
            track_session_activity()

    @app.template_filter('status_es')
    def status_es(status):
        STATUS_MAP = {
            'pending_payment': 'Pendiente de pago',
            'paid': 'Pagado',
            'preparing': 'Preparando',
            'ready_for_pickup': 'Listo para recoger',
            'delivered': 'Entregado',
            'cancelled': 'Cancelado',
        }
        return STATUS_MAP.get(status, status)

    @app.template_filter('role_es')
    def role_es(role):
        ROLE_MAP = {
            'superuser': 'Superusuario',
            'administrator': 'Administrador',
            'employee': 'Empleado',
            'customer': 'Cliente',
        }
        return ROLE_MAP.get(role, role)

    @app.template_filter('payment_status_es')
    def payment_status_es(status):
        PAYMENT_MAP = {
            'pending': 'Pendiente',
            'verified': 'Verificado',
            'cancelled': 'Cancelado',
        }
        return PAYMENT_MAP.get(status, status)

    @app.context_processor
    def inject_cart_count():
        cart = session.get('cart', {})
        count = sum(item.get('quantity', 0) for item in cart.values())
        return {'cart_count': count}

    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        if request.endpoint == 'auth.logout':
            logout_user()
            session.clear()
            flash('Has cerrado sesión.', 'info')
            return redirect(url_for('public.index'))
        return error.description, 400

    @app.errorhandler(403)
    def forbidden(error):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    @app.errorhandler(429)
    def rate_limited(error):
        return render_template('errors/429.html'), 429

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=app.config.get('DEBUG', False))
