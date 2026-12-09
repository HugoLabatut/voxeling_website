"""
-> Gestionara - wsgi.py
-> WSGI entry point
-> Copyright (c) Voxeling. All rights reserved.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'voxeling_website.settings')

application = get_wsgi_application()
