# Account console acceptance gates

The account console must use a dedicated, approved identity provider. Do not copy another project's credentials, sessions, or user database. The identity boundary must verify the provider's issuer, signature, audience, expiry and stable subject. The account inventory keys ownership by issuer and subject, never a caller-supplied user ID, email or display name.

The inventory domain model is intentionally independent from agent access. Adding an inventory record is not device pairing; a record cannot mark a machine online or grant any remote action. Current implementation is in-memory and is not an authenticated deployed service.

## Product acceptance

| Gate | Required evidence |
| --- | --- |
| AC01 Account login | real login/logout with a dedicated approved identity provider and expiring sessions |
| AC02 Ownership | separate accounts cannot list, access or remove each other's records; tests for identity namespaces |
| AC03 Persistence | durable account/device records, backup, account revocation and restart tests |
| AC04 Device consent | separately verified owner authorization, visibility, revocation, bounded scope |
| AC05 Browser console | real desktop and mobile login, empty state, device status, revoke, no cross-account data |
| AC06 Public service | approved HTTPS deployment, independently reviewed auth and access boundaries |
| AC07 Remote operations | only approved device-owner-authorized operations; customer deployment subject to customer security policy |

The current public site is an informational page. It is not an account console, and the account inventory model must not be advertised as a completed account backend. Public execution of unrestricted commands, and circumvention of a customer's endpoint-security policy, are outside this acceptance plan.
