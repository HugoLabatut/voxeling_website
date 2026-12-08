# Ce qu'un module importe pour s'accrocher à Gestionara (voir docs/modules.md)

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
