.. _running-argus-below-a-sub-path:

=====================================
Running Argus below a sub-path
=====================================

Argus is normally served from the root of a domain, as
``https://argus.example.org/``. It can instead be served from a sub-path of a
domain it shares with something else, as ``https://example.org/argus/``, by
setting the :setting:`ARGUS_SITE_SUBURL` environment variable::

    ARGUS_SITE_SUBURL=argus

One prefix covers the entire site. The frontend moves to ``/argus/``, and with
it the API to ``/argus/api/``, the admin to ``/argus/admin/``, the static files
to ``/argus/static/`` and the health check to ``/argus/.still-alive/``.

The reverse proxy must not strip the prefix
===========================================

.. warning::

   Argus generates URLs that contain the sub-path, so whatever sits in front
   of it has to pass requests through with the prefix intact. A proxy that
   strips ``/argus`` before forwarding hands Argus paths that match none of
   its URLs, so every request gets a 404.

   In nginx, any path after the host in ``proxy_pass``, even a lone ``/``,
   replaces the matched ``location`` prefix. Of these two alternatives in a
   ``location /argus/`` block:

   .. code-block:: nginx

      proxy_pass http://127.0.0.1:8000;   # keeps /argus/
      proxy_pass http://127.0.0.1:8000/;  # strips /argus/

Configure the sub-path in Argus, not in the web server
=======================================================

WSGI servers have their own ways of declaring that an application is mounted
below a path: ``mount`` with ``manage-script-name`` in uWSGI, the
``SCRIPT_NAME`` environment variable in gunicorn, ``WSGIScriptAlias`` in
mod_wsgi. These reach Django as ``SCRIPT_NAME``.

Argus ignores ``SCRIPT_NAME`` by setting Django's ``FORCE_SCRIPT_NAME`` to an
empty string. :setting:`ARGUS_SITE_SUBURL` puts the prefix into Argus's own
URL patterns instead, where it holds everywhere. The script prefix that
``SCRIPT_NAME`` and ``FORCE_SCRIPT_NAME`` set is kept per thread, so a URL built
in another thread, such as in a background worker, can lose it. See `Django
ticket #35985 <https://code.djangoproject.com/ticket/35985>`_.

A server mount strips the prefix before handing the request over, just like a
proxy that strips it. With both a server mount and
:setting:`ARGUS_SITE_SUBURL` configured, a request for ``/argus/incidents/``
arrives as ``/incidents/`` and matches nothing, so Argus answers 404 at its own
documented address. With a server mount alone, requests reach Argus, but every
link it generates points at the root of the domain.

Cookies are shared with whatever else lives on the domain
=========================================================

Cookies are scoped to a host, not to a path prefix. An application at
``https://example.org/`` and an Argus at ``https://example.org/argus/`` are the
same origin as far as the browser is concerned, so a cookie either of them sets
with the same name as the other will overwrite it.

Argus uses Django's default cookie names, ``sessionid`` and ``csrftoken``. If
the application at the domain root is also a Django site using its defaults,
give one of them different names, for instance in Argus's ``localsettings.py``::

    SESSION_COOKIE_NAME = "argus_sessionid"
    CSRF_COOKIE_NAME = "argus_csrftoken"

Scoping the cookie path instead is not enough. When two cookies of the same
name arrive, browsers generally send the one with the longer path first, and
Django keeps the last value it sees, so the root application's cookie tends to
win regardless.

The symptoms are worth recognising, because neither points at cookies: users
appear to be logged out of one application at random, or form submissions fail
with a CSRF verification error.

Authenticating with OpenID Connect
==================================

The redirect URI Argus hands its identity provider is derived from the
urlconf, so it follows the sub-path automatically. The URI registered with the
provider is not, and has to be updated to match, for instance from
``https://example.org/oidc/complete/oidc/`` to
``https://example.org/argus/oidc/complete/oidc/``.

Permalinks in notifications and tickets
=======================================

:setting:`ARGUS_FRONTEND_URL` is used to build links back to Argus from
notifications and tickets. The sub-path is appended to it automatically, so
both ``https://example.org`` and ``https://example.org/argus`` yield permalinks
below ``https://example.org/argus/``.
