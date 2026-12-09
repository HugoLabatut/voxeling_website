"""
-> Gestionara - asgi.py
-> ASGI entry point
-> Copyright (c) Voxeling. All rights reserved.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'voxeling_website.settings')

application = get_asgi_application()
