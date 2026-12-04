from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.http import Http404  # <-- YEH NAYI LINE IMPORT KAREIN

# ==============================================================================
# 1. AUTHENTICATION & AUTHORIZATION DECORATORS
# ==============================================================================

def role_required(allowed_roles=None):
    """
    Custom decorator that verifies if a user is both authenticated 
    and holds a role permitted to access the requested view.
    """
    if allowed_roles is None:
        allowed_roles = []

    def decorator(view_func):
        @wraps(view_func)
        @login_required(login_url='login') 
        def _wrapped_view(request, *args, **kwargs):
            
            # Verify if the authenticated user's role exists within the provided allowed_roles list
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            
            # STEALTH MODE: Agar role match nahi karta, toh 404 (Page Not Found) show kar do
            raise Http404("Page not found") 
            
        return _wrapped_view
    return decorator