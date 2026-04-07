from __future__ import absolute_import, unicode_literals

# Import Celery app so it's always available when Django starts
from .celery import app as celery_app

__all__ = ('celery_app',)
