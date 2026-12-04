# Independent account console

Flint Remote uses Django 5.2.20 LTS for account authentication, password hashing,
CSRF protection, server-side sessions and database migrations. Login throttling
uses django-axes 8.3.1 with its database handler. Gunicorn 27.0.1 provides the
loopback-only WSGI server. The Python runtime is 3.10; the available Axes 9.x
releases require Python 3.11+, so the 8.x database backend is pinned for now.
All six dependencies are version- and hash-pinned in account_service/requirements.lock.

## Scope

The account console supports invitation-only registration, login, logout and a
persistent, account-isolated device inventory. Manual inventory entries are not registered agents. A separate status-only registration records explicitly authorized client heartbeats; it cannot confer execution permissions. No existing website account database is
used. This is not a production remote-control console.

## Local development

Install the locked requirements in a dedicated virtual environment and set
DJANGO_SETTINGS_MODULE=account_service.settings and FLINT_ACCOUNT_DEV=1.
Set FLINT_ACCOUNT_DB to a private path before running migrations.

Run python -m django migrate, then python -m django test account_service.
For local evaluation only, use python -m django runserver 127.0.0.1:8000.
The login route is /tools/flint-remote/account/login/.

## Server deployment

Use a dedicated non-login OS user, read-only application directory, separate
private database directory and a freshly generated server secret in a file
readable only by root and the service group. Never use the development secret
in production. The systemd and nginx examples are in deploy/account/.

The WSGI service must bind to loopback. The trusted HTTPS proxy must overwrite
X-Real-IP and X-Forwarded-Proto; the application must not accept direct network
traffic. The existing HTTPS proxy enforces HSTS. The Django deployment check
therefore reports W004 intentionally; it is not a waiver for TLS.

No default account is provisioned. An authorized operator can run the Django
issue_invite management command using the service's dedicated settings and
identity. Deliver the single-use invitation privately. The user chooses their
own password on the HTTPS registration page; do not log or share the password.

Run prune_account_state periodically with the same service identity to remove
expired sessions, invitations and old failed-login records. Back up the dedicated
database with SQLite's online backup API, restrict backup access, and test restore
before calling this a production service. Password recovery currently requires
an authorized operator; public email reset is not implemented.

## Security and acceptance

Current coverage: invitation replay/expiry, hashed passwords, CSRF, session
logout, account isolation, ownership checks, login lockouts and escaped
user-controlled names. No shell, file transfer or remote MCP endpoint is exposed by the account service. The separate status endpoints register only status reporting, never command dispatch. Remote operations require a separate
reviewed authorization and device-consent design.

## Deployment status (2026-12-04)

Six account acceptance tests passed twice, and the existing JavaScript suite passed 13/13. The independent account service was deployed on the public HTTPS site; registration, login and CSS routes return HTTP 200, and anonymous access to the inventory redirects to login. The authorized live two-account HTTPS check passed registration, login, secure cookies, HSTS, isolation, denied unauthorized removal and logout. Temporary synthetic account fixtures were removed. No remote control acceptance is claimed.

## Status registration

The status client and the independent account service exchange an expiring,
one-use invitation and a separate eight-hour status credential. The browser
session is never reused as a device credential. The server stores only the
credential digest, owner, user-selected label, OS family, and timestamps.
The client sends empty heartbeats every 30 seconds; the UI marks a registration
offline after 90 seconds without a heartbeat. These are client-reported status
records, not proof of trusted hardware. The foreground client does not accept
instructions, read files, create a background service, or persist its credential.

Publish the standalone client directly from src/status-client.mjs alongside
the static product site, preserving its source for inspection.

Local status acceptance: seven account/status tests and four client tests
passed in addition to the existing account and MCP regression tests. The approved live HTTPS status registration and heartbeat test passed from a separate client machine. Two account-owned registrations, cross-account revocation denial, owner revocation, disconnect, offline display and cleanup were verified. This does not establish remote command execution.
