from argus.site.settings.base import *

ROOT_URLCONF = "argus.htmx.root_urls"

LOGIN_URL = "htmx:login"
LOGOUT_URL = "htmx:logout"
LOGIN_REDIRECT_URL = "htmx:incident-list"
LOGOUT_REDIRECT_URL = "htmx:incident-list"
