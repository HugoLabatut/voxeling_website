"""
-> Gestionara - __init__.py
-> Python SDK: what a module imports to hook into Gestionara (see docs/modules.md)
-> Copyright (c) Voxeling. All rights reserved.
"""

# Public contract: these names stay valid when Gestionara's own code is renamed or moved.
# Loaded by the modules' apps.py, so nothing here may import models: see security.py and invoicing.py.

from voxeling_main.modules import (
    BlockError,
    ModuleBlock,
    ModuleConfig,
    ModuleTask,
    has_module_permission,
    module_permission,
)

__all__ = [
    "BlockError",
    "ModuleBlock",
    "ModuleConfig",
    "ModuleTask",
    "has_module_permission",
    "module_permission",
]
