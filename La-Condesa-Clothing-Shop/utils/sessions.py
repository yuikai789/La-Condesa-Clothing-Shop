from flask import session, request
from flask_login import current_user

from utils.datetime_utils import utcnow
from utils.tokens import password_fragment


def _session_password_mark(user):
    return password_fragment(user.password_hash)


def set_session_auth_mark(user):
    session['pw_sig'] = _session_password_mark(user)


def session_is_valid(user):
    mark = session.get('pw_sig')
    if not mark:
        return False
    return mark == _session_password_mark(user)


def track_session_activity():
    if current_user.is_authenticated:
        session['last_activity'] = utcnow().isoformat()
        session['user_agent'] = request.headers.get('User-Agent')
        session['ip_address'] = request.remote_addr
