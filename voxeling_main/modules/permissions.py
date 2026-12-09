"""
-> Gestionara - permissions.py
-> Module permissions
-> Copyright (c) Voxeling. All rights reserved.
"""

from rest_framework.permissions import BasePermission

from .registry import is_enabled

def has_module_permission(user, module, codename):
    # Staff have every module permission
    if not user.is_authenticated or not user.is_active:
        return False
    if user.is_staff or user.is_superuser:
        return True
    return user.has_perm(f"{module}.{codename}")

def module_permission(module, codename=None):
    # Module enabled, Gestionara user and, if codename is given, permission granted to their role
    class ModulePermission(BasePermission):
        message = "Vous n'avez pas accès à cette partie du module."

        def has_permission(self, request, view):
            user = request.user
            if not is_enabled(module) or not user.is_authenticated:
                return False
            if not (user.is_staff or user.groups.filter(name="Employee").exists()):
                return False
            return codename is None or has_module_permission(user, module, codename)

    ModulePermission.__name__ = f"ModulePermission_{module}_{codename or 'access'}"
    return ModulePermission
