"""
WSGI config for keepsake_project project.

It exposes the WSGI callable as a module-level variable named ``application``
(and ``app`` for Vercel's Python WSGI runtime).
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'keepsake_project.settings')

application = get_wsgi_application()
app = application
