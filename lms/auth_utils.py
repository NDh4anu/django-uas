import jwt
from datetime import datetime, timedelta
from django.conf import settings

JWT_EXPIRE_MINUTES = 30


def create_jwt(user):
    """Create a JWT token for the given user."""
    payload = {
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
        "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
