from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role not in roles:
                abort(403)
            if getattr(current_user, "is_blocked", False):
                flash("Your account has been blocked by the admin.", "danger")
                return redirect(url_for("auth.logout"))
            return f(*args, **kwargs)
        return wrapped
    return decorator
