from functools import wraps

from flask import abort, current_app, g, redirect, request, session, url_for
from werkzeug.local import LocalProxy


class UserMixin:
    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)


class AnonymousUser:
    is_authenticated = False
    is_active = False
    is_anonymous = True

    def has_permission(self, code):
        return False


class LoginManager:
    def __init__(self):
        self.login_view = None
        self._user_callback = None

    def init_app(self, app):
        app.extensions = getattr(app, "extensions", {})
        app.extensions["login_view"] = self.login_view
        app.before_request(self._load_user)

    def user_loader(self, callback):
        self._user_callback = callback
        return callback

    def _load_user(self):
        user_id = session.get("_user_id")
        if user_id and self._user_callback:
            g.current_user = self._user_callback(user_id)
        else:
            g.current_user = AnonymousUser()


def _get_current_user():
    return getattr(g, "current_user", AnonymousUser())


current_user = LocalProxy(_get_current_user)


def login_user(user):
    session["_user_id"] = user.get_id()


def logout_user():
    session.pop("_user_id", None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            login_view = current_app.extensions.get("login_view") if hasattr(current_app, "extensions") else None
            endpoint = login_view or "auth.login"
            return redirect(url_for(endpoint, next=request.full_path))
        return view(*args, **kwargs)

    return wrapped
