from functools import wraps

from flask import session, jsonify

from backend.db import get_db_cursor


def _load_active_user():
    """Oturumdaki kullanıcının aktif olduğunu ve güncel rolünü veritabanından doğrular."""
    user_id = session.get("user_id")
    if not user_id:
        return None, (jsonify({"error": "Bu işlem için giriş yapmalısınız."}), 401)

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                "SELECT user_id, role, account_status FROM users WHERE user_id = %s",
                (user_id,),
            )
            user = cursor.fetchone()
    except Exception:
        return None, (jsonify({"error": "Oturum doğrulanamadı."}), 500)

    if not user or user["account_status"] != "active":
        session.clear()
        return None, (jsonify({"error": "Hesabınız askıya alınmıştır veya aktif değildir."}), 403)

    session["role"] = user["role"]
    return user, None


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        _, err = _load_active_user()
        if err is not None:
            return err
        return func(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user, err = _load_active_user()
            if err is not None:
                return err

            if user["role"] not in allowed_roles:
                return jsonify({
                    "error": "Bu işlem için yetkiniz bulunmuyor."
                }), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator
