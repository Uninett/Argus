from django.core.handlers.wsgi import WSGIHandler
from django.test import RequestFactory, SimpleTestCase
from django.urls import set_script_prefix


class TestScriptNameFromTheWebServer(SimpleTestCase):
    def test_given_a_mount_point_declared_by_the_web_server_it_should_ignore_it(self):
        status, headers = serve("/incidents/", SCRIPT_NAME="/elsewhere")
        self.assertEqual(status, "302 Found")
        self.assertEqual(headers["Location"], "/accounts/login/?next=/incidents/")


def serve(path_info: str, **environ) -> tuple[str, dict]:
    """Pass a request through Django's WSGI handler, as a web server would

    Unlike the test client, the handler takes the script prefix from the
    request. It leaves that thread-local prefix set, so it is reset here.
    """
    captured = {}

    def start_response(status, headers, exc_info=None):
        captured["status"] = status
        captured["headers"] = dict(headers)

    request_environ = RequestFactory().get(path_info, **environ).environ
    try:
        WSGIHandler()(request_environ, start_response).close()
    finally:
        set_script_prefix("/")
    return captured["status"], captured["headers"]
