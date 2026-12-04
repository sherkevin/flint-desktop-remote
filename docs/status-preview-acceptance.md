# Account-linked status preview acceptance

Date: 2026-12-04.

This milestone adds foreground, consent-based status registration, not remote
execution. It is independent of the local read-only MCP gateway.

| Gate | Evidence | Result |
| --- | --- | --- |
| Independent account registration and session security | Two synthetic accounts registered and logged in over HTTPS; secure HttpOnly cookies, HSTS, logout and anonymous redirects checked | Passed |
| Account inventory isolation | Actual HTTPS test: separate records and denied cross-account removal; synthetic fixtures cleaned up | Passed |
| Account and status regression | Django 13/13, including seven new status registration and revocation tests | Passed |
| Client and website regression | Node 17/17, including four status client tests | Passed |
| Private database backup before additive migration | SQLite backup completed and quick_check returned ok; backup mode 0600 | Passed |
| Public service availability | Product, login and standalone client returned HTTP 200; malformed status registration returned 400; unauthenticated heartbeat returned 401 | Passed |
| Authenticated cross-network status flow | Approved live test: two independent account invitations; VIP client registration and heartbeats over public HTTPS; account isolation, denied cross-account revocation, owner revoke, disconnect, offline display and fixture cleanup | Passed |
| General remote operation parity | The status service does not receive or dispatch remote actions | Not delivered |

The standalone client requires explicit local consent and sends only the chosen
label, OS family and empty status heartbeats. It keeps the status credential in
memory, ends the foreground session on exit, and never accepts commands.
The server marks a device offline after 90 seconds without a heartbeat.
This reports client presence, not hardware attestation.

Product: https://flintw.com/tools/flint-remote/
Account: https://flintw.com/tools/flint-remote/account/login/
Status client: https://flintw.com/tools/flint-remote/status-client.mjs
Status client SHA-256:
c2fa3a810f89beea75e8e7085541b1ff2f709cca9dc3e152c976d073e4820c7f

No complete remote administration or production security acceptance is claimed.


## Fixed live-presence extension

The new check_device_connection MCP tool sends an empty, single-use presence
challenge to a registered foreground client which explicitly opted in. Both the
account grant and device session must authorize this scope; a challenge expires
after 20 seconds and the device may receive at most one per 20-second interval.
No command, path, script, task type, or arbitrary data is transmitted.
The response reports whether the device acknowledged and the measured
server-side elapsed time (including polling delay, not network RTT alone).
Django 27/27 and Node 22/22 passed, including cross-account denial, revocation,
expiry, replay, payload rejection and old-client compatibility. A real public HTTPS integration test passed using the standard MCP SDK and a VIP device client. The device acknowledged in 617 ms including polling delay. A further request after disconnect was rejected. Synthetic fixtures for that successful test were removed. The distinct Claude Code model-driven cross-machine test has not passed; its tool invocation was blocked. The second Windows machine specified by the owner has not been enrolled or tested.


## Shared test-directory listing acceptance

The approved public HTTPS test completed successfully. Using the standard MCP
SDK, the controller requested a fresh listing from an explicitly shared
synthetic test directory on the VIP Linux device. The returned entries were
docs (directory), first-test.txt (file), and fresh-test.txt (file). The last file
was created after local workspace binding. Nested entries and dot-prefixed
entries were omitted. Elapsed time including polling was 1074 ms.
An arbitrary path argument was rejected and a disconnected device could no
longer be queried. All temporary account, device and directory fixtures from
this test were removed.

Regression results: Django 32/32, Node 25/25, Windows local listing tests 3/3.
The new client and service are deployed on the public website.

**Project status remains incomplete.** The public test used the MCP SDK, not a
successful model-driven Claude Code invocation on the actual second Windows
machine. No general remote shell, arbitrary file content access or process
management is implemented. The shared directory feature is not a substitute for
Desktop Commander Remote feature parity. Further production security review
and authorized real-device acceptance are outstanding.
