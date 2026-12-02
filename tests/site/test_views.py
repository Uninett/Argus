from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, TestCase, tag
from django.urls import reverse

from rest_framework import status

from argus.auth.factories import AdminUserFactory, PersonUserFactory
from argus.site.views import error


@tag("integration")
class TestAPIV1GoneView(TestCase):
    def test_api_v1_root_returns_410_on_access(self):
        for path in ("/api/v1/", "/api/v1/gurglefoomimi"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, status.HTTP_410_GONE)


@tag("integration")
class TestAboutView(TestCase):
    def test_it_should_always_return_200(self):
        response = self.client.get(reverse("about"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestHealthCheckView(TestCase):
    def test_it_should_always_return_204(self):
        response = self.client.get(reverse("health-check"))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class TestFaviconRedirect(SimpleTestCase):
    def test_it_should_redirect_anonymous_visitors_to_the_static_favicon(self):
        response = self.client.get("/favicon.ico")
        self.assertRedirects(response, "/static/favicon.svg", fetch_redirect_response=False)


class TestAdminSiteUrl(TestCase):
    def test_it_should_link_the_admin_back_to_the_site_root(self):
        self.client.force_login(AdminUserFactory())
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.context["site_url"], "/")


class TestErrorView(TestCase):
    def setUp(self):
        self.user = PersonUserFactory()
        self.factory = RequestFactory()

    def test_error_view_no_code_returns_bad_request(self):
        request = self.factory.get(reverse("error"))
        request.user = self.user
        response = error(request)
        self.assertEqual(response.status_code, 400)

    def test_error_view_invalid_input_returns_bad_request(self):
        request = self.factory.get(reverse("error"), {"status-code": "not-a-number"})
        request.user = self.user
        response = error(request)
        self.assertEqual(response.status_code, 400)

    def test_error_view_unsupported_code_returns_bad_request(self):
        request = self.factory.get(reverse("error"), {"status-code": "666"})
        request.user = self.user
        response = error(request)
        self.assertEqual(response.status_code, 400)

    def test_error_view_valid_status_codes(self):
        status_codes = [400, 401, 403, 410]

        for status_code in status_codes:
            with self.subTest(status_code=status_code):
                request = self.factory.get(reverse("error"), {"status-code": str(status_code)})
                request.user = self.user
                response = error(request)
                self.assertEqual(response.status_code, status_code)
                self.assertIn(str(status_code), response.content.decode())

    def test_error_view_404(self):
        request = self.factory.get(reverse("error"), {"status-code": "404"})
        request.user = self.user
        with self.assertRaises(Http404):
            response = error(request)
            self.assertEqual(response.status_code, 404)
            self.assertIn(str(404), response.content.decode())

    def test_error_view_500(self):
        request = self.factory.get(reverse("error"), {"status-code": "500"})
        request.user = self.user
        with self.assertRaises(Exception):
            response = error(request)
            self.assertEqual(response.status_code, 500)
            self.assertIn(str(500), response.content.decode())


class TestMetadataView(TestCase):
    def test_it_should_link_to_the_schema_of_each_api_version(self):
        schemas = self.client.get(reverse("metadata")).json()["jsonapi-schema"]
        self.assertEqual(schemas["v2"], "/api/v2/schema/")
        self.assertEqual(schemas["v3"], "/api/v3/schema/")
