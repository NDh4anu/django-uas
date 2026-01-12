from functools import wraps
from ninja.errors import HttpError

def require_role(*allowed_roles):
    """
    Decorator to enforce role-based access control.
    
    Args:
        allowed_roles: Tuple of roles that are allowed to access the endpoint
        
    Usage:
        @require_role("admin", "dosen")
        def some_endpoint(request):
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            # Check if user is authenticated
            if not hasattr(request, 'auth') or not request.auth:
                raise HttpError(401, "Authentication required")
            
            user = request.auth
            
            # Check if user has required role
            if user.role not in allowed_roles:
                raise HttpError(
                    403, 
                    f"Access denied. Required roles: {', '.join(allowed_roles)}. Your role: {user.role}"
                )
            
            return func(request, *args, **kwargs)
        return wrapper
    return decorator


def is_admin_or_dosen(user):
    """Check if user is admin or dosen."""
    return user.role in ['admin', 'dosen']


def is_admin(user):
    """Check if user is admin."""
    return user.role == 'admin'


def is_dosen(user):
    """Check if user is dosen."""
    return user.role == 'dosen'


def is_mahasiswa(user):
    """Check if user is mahasiswa."""
    return user.role == 'mahasiswa'


def can_manage_courses(user):
    """Check if user can create/update/delete courses."""
    return user.role in ['admin', 'dosen']


def can_grade_submissions(user):
    """Check if user can grade submissions."""
    return user.role in ['admin', 'dosen']


def can_create_lessons(user):
    """Check if user can create lessons."""
    return user.role in ['admin', 'dosen']


def can_create_assignments(user):
    """Check if user can create assignments."""
    return user.role in ['admin', 'dosen']