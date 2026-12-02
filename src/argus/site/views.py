import logging
from importlib.metadata import PackageNotFoundError, version as import_version

from packaging.version import InvalidVersion, parse as parse_version

from django.conf import settings
from django.http import (
    Http404,
    HttpResponseBadRequest,
)
from django.shortcuts import render, reverse
from django.views.decorators.http import require_GET
from django.utils.html import escape

from rest_framework.views import APIView
from rest_framework import permissions
from rest_framework import status as drf_status
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from argus.constants import API_STABLE_VERSION, API_STABLE_SCHEMA_VIEWNAME
from argus.util.http import HttpResponseNoContent
from .serializers import MetadataSerializer

LOG = logging.getLogger(__name__)


def get_version():
    version = _get_version()
    try:
        return str(parse_version(version))
    except InvalidVersion:
        return "unknown"


def _get_version():
    try:
        from argus.version import __version__

        return __version__
    except (ModuleNotFoundError, ImportError):
        pass
    try:
        return import_version("argus-server")
    except PackageNotFoundError:
        pass
    return "unknown"


# HTML


# fmt: off
def index(request):
    context = {
        "page_title": "Home",
        "frontend": settings.FRONTEND_URL,
    }
    return render(request, "index.html", context=context)
index.login_required = False
# fmt: on


# fmt: off
def health_check(request):
    return HttpResponseNoContent()
health_check.login_required = False
# fmt: on


# fmt: off
@require_GET
def error(request):
    error_codes = [400, 401, 403, 404, 410, 500]
    errors = ", ".join(map(str, error_codes))
    status_code = (request.GET.get("status-code", None))
    if status_code is None:
        errormsg = "No status code provided"
        LOG.error(errormsg)
        return HttpResponseBadRequest(errormsg)

    if str(status_code).isdigit():
        status_code = int(status_code)

    if status_code not in error_codes:
        errormsg = f'Status code {escape(status_code)} not in {errors}'
        LOG.error(f"{status_code} {errormsg}")
        return HttpResponseBadRequest(errormsg)

    errormsg = f'This is a test {status_code} error, please ignore'
    LOG.error(f"{status_code} {errormsg}")
    if status_code == 404:
        raise Http404(errormsg)
    elif status_code == 500:
        raise Exception(errormsg)
    else:
        return render(request, f'{status_code}.html', status=status_code)
# fmt: on


# fmt: off
@require_GET
def about(request):
    template_name = "htmx/about.html"
    context = {
        "page_title": "About",
    }
    return render(request, template_name, context=context)
about.login_required = False
# fmt: on


# JSON


class API410GoneView(APIView):
    permission_classes = [permissions.AllowAny]
    message = "Gone"  # Override in .as_view()

    @extend_schema(exclude=True)
    def get(self, request, *_, **__):
        data = {
            "status_code": drf_status.HTTP_410_GONE,
            "status": self.message,
        }
        return Response(data, status=drf_status.HTTP_410_GONE)

    # suport all http verbs
    post = get
    head = get
    put = get
    patch = get
    delete = get


@extend_schema_view(get=extend_schema(responses=MetadataSerializer))
class MetadataView(APIView):
    http_method_names = ["get", "head", "options", "trace"]
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    login_required = False

    def get(self, request, format=None):
        metadata = {
            "server-version": get_version(),
            "api-version": {
                "stable": API_STABLE_VERSION,
            },
            "jsonapi-schema": {
                "stable": reverse(API_STABLE_SCHEMA_VIEWNAME),
                "v2": reverse("v2:openapi:schema"),
                "v3": reverse("v3:openapi:schema"),
            },
            "ticket_plugin": getattr(settings, "TICKET_PLUGIN", None),
            "destination_plugins": getattr(settings, "MEDIA_PLUGINS", None),
        }
        return Response(metadata)
