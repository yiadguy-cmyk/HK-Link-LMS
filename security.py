"""Cross-cutting access control: the RBAC route decorator."""

from functools import wraps

from flask import jsonify, session


# =====================================================================
# ROLE-BASED ACCESS CONTROL (RBAC) DECORATOR
# =====================================================================
def require_roles(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = session.get("user")
            if not user:
                return jsonify({"error": "Authentication required. Please sign in first."}), 401
            if allowed_roles and user["role"] not in allowed_roles:
                return jsonify({"error": f"Forbidden: Requires {' or '.join(allowed_roles)} role."}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


