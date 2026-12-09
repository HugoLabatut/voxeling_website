"""
-> Gestionara - contract.py
-> Module contract: blocks, tasks and errors
-> Copyright (c) Voxeling. All rights reserved.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Callable

# Imports no model: modules read it while Django loads.

class BlockError(ValueError):
    # The message is shown as is in Gestionara
    pass

@dataclass(frozen=True)
class ModuleBlock:
    # Its full type is "<module>.<name>"
    name: str
    label: str
    template: str
    # Receives editor data; returns clean data or raises BlockError
    clean: Callable[[dict], dict]
    # Prepares template data; None hides the block
    display: Callable[[dict], dict | None] | None = None
    in_columns: bool = False

@dataclass(frozen=True)
class ModuleTask:
    # Run by "manage.py modules run-tasks" (cron every 5 minutes)
    name: str
    run: Callable[[], object]
    every: timedelta
