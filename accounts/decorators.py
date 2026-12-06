from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(allowed_roles):
    """
    Decorator to ensure user is logged in and belongs to one of the allowed roles.
    Admins / superusers are always permitted.
    If unauthorized, redirects user to their own dashboard with an informative message.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.warning(
                request,
                f"You do not have permission to view that page. You have been redirected to your personal dashboard."
            )
            return redirect('accounts:dashboard_redirect')
        return _wrapped_view
    return decorator
