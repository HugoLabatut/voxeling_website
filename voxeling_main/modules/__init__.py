"""
-> Gestionara - __init__.py
-> What a module imports to hook into Gestionara (see docs/modules.md)
-> Copyright (c) Voxeling. All rights reserved.
"""

from .config import ModuleConfig
from .contract import BlockError, ModuleBlock, ModuleTask
from .permissions import has_module_permission, module_permission

__all__ = [
    "BlockError",
    "ModuleBlock",
    "ModuleConfig",
    "ModuleTask",
    "has_module_permission",
    "module_permission",
]
