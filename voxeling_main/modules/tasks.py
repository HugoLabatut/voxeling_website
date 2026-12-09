"""
-> Gestionara - tasks.py
-> Runs the scheduled tasks of modules
-> Copyright (c) Voxeling. All rights reserved.
"""

import logging
import traceback

from django.utils import timezone

from .registry import enabled_module_names, module_configs

logger = logging.getLogger(__name__)

def run_due_tasks(now=None):
    # A failing task doesn't stop the others
    from voxeling_main.models import ModuleTaskRun

    now = now or timezone.now()
    enabled = enabled_module_names()
    results = []

    for config in module_configs():
        if config.module_name not in enabled:
            continue
        for task in config.tasks:
            run, _ = ModuleTaskRun.objects.get_or_create(module=config.module_name, task=task.name)
            if run.last_run and run.last_run + task.every > now:
                continue
            # Claims the task; skip if another run already took it
            claimed = ModuleTaskRun.objects.filter(pk=run.pk, last_run=run.last_run).update(last_run=now)
            if not claimed:
                continue
            try:
                task.run()
            except Exception:
                logger.exception("Tâche %s.%s en échec", config.module_name, task.name)
                ModuleTaskRun.objects.filter(pk=run.pk).update(last_error=traceback.format_exc()[-4000:])
                results.append((config.module_name, task.name, False))
            else:
                ModuleTaskRun.objects.filter(pk=run.pk).update(last_error="")
                results.append((config.module_name, task.name, True))
    return results
