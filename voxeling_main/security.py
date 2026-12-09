"""
-> Gestionara - security.py
-> Login throttling on every entry point, and per-IP rate limits
-> Copyright (c) Voxeling. All rights reserved.
"""

import hashlib

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver

from .analytics import client_ip

# Failures are counted per IP and username, so nobody can lock out someone else's account,
# and per IP across usernames, against password spraying
LOGIN_MAX_FAILURES = 5
LOGIN_MAX_IP_FAILURES = 20
LOGIN_LOCKOUT_SECONDS = 15 * 60

def cache_key(scope, *parts):
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return f"gestionara:{scope}:{digest}"

def login_keys(request, username):
    ip = client_ip(request)
    return cache_key("login", ip, (username or "").strip().lower()), cache_key("login-ip", ip)

def login_locked(request, username):
    user_key, ip_key = login_keys(request, username)
    return cache.get(user_key, 0) >= LOGIN_MAX_FAILURES or cache.get(ip_key, 0) >= LOGIN_MAX_IP_FAILURES

def count_hit(key, seconds):
    # The window restarts at each hit: a lock lasts until the attempts stop
    count = cache.get(key, 0) + 1
    cache.set(key, count, seconds)
    return count

def rate_limited(request, scope, limit, seconds):
    # True once this IP has used up its quota; otherwise uses one
    key = cache_key(scope, client_ip(request))
    if cache.get(key, 0) >= limit:
        return True
    count_hit(key, seconds)
    return False

class ThrottledModelBackend(ModelBackend):
    # Applies to every login form: Gestionara, Django admin, and any future one
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(get_user_model().USERNAME_FIELD)
        if request is not None and login_locked(request, username):
            raise PermissionDenied
        return super().authenticate(request, username=username, password=password, **kwargs)

@receiver(user_login_failed, dispatch_uid="gestionara-count-login-failure")
def count_login_failure(sender, credentials, request=None, **kwargs):
    if request is None:
        return
    for key in login_keys(request, credentials.get("username", "")):
        count_hit(key, LOGIN_LOCKOUT_SECONDS)

@receiver(user_logged_in, dispatch_uid="gestionara-clear-login-failures")
def clear_login_failures(sender, request, user, **kwargs):
    if request is not None:
        cache.delete(login_keys(request, user.get_username())[0])
