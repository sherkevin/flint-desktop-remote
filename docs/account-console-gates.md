# Account console acceptance gates

The selected account console uses an independent Django authentication service. Do not copy another project's credentials, sessions, or user database. The Django authentication boundary validates server-side sessions and the ORM keys ownership by the authenticated user primary key, never a caller-supplied user ID, email or display name.

The inventory domain model is intentionally independent from agent access. Adding an inventory record is not device pairing; a record cannot mark a machine online or grant any remote action. The deployed Django service persists account-owned records in its dedicated SQLite database. Separate status registrations record client-reported presence, not device control permissions.

## Product acceptance

| Gate | Required evidence |
| --- | --- |
| AC01 Account login | real independent account registration/login/logout with expiring server-side sessions |
| AC02 Ownership | separate accounts cannot list, access or remove each other's records; tested ORM owner filtering |
| AC03 Persistence | durable account/device records, backup, account revocation and restart tests |
| AC04 Device consent | separately verified owner authorization, visibility, revocation, bounded scope |
| AC05 Browser console | real desktop and mobile login, empty state, device status, revoke, no cross-account data |
| AC06 Public service | approved HTTPS deployment, independently reviewed auth and access boundaries |
| AC07 Remote operations | only approved device-owner-authorized operations; customer deployment subject to customer security policy |

The static product site is separate from the account console. The Django inventory and status service remains independent of remote execution and must not be advertised as a complete remote management backend. Public execution of unrestricted commands, and circumvention of a customer's endpoint-security policy, are outside this acceptance plan.

## 2026-12-04 update

AC01 and AC02: actual HTTPS registration, login, cross-account isolation and
logout passed using synthetic accounts; the fixtures were cleaned up.
AC04 status-only scope: local and approved public HTTPS tests passed, including account ownership and revocation. No remote
operation grant has been added. AC03, AC05, AC06 and AC07 still require their
respective acceptance evidence; the existing local MCP gateway is not a
public remote execution service.
