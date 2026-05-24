import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "btm_battery_dispatch.settings")

application = get_wsgi_application()
