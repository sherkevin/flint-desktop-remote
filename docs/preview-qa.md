# Preview acceptance review

The service is deliberately restricted to loopback and read-only workspace inspection. This review covers the existing preview only, not production remote administration.

## Test evidence

The baseline suite and two additional automated tests passed on Linux (5/5, no failures). The additional tests verify that a device credential cannot manage or enroll peers, revoke another device, or submit a result for an unassigned request. Revocation of one enrolled device does not invalidate another device's credential. Expired enrollment codes and invalid input are rejected. The default integration suite uses a synthetic executor; previous real-executor verification is recorded separately.

## Release blockers

- Clean install: the manifest declares an optional upstream dependency whose package entry is absent from the lockfile. Local tests reuse installed dependencies, so passing local tests do not establish reproducible installation. GitHub CI remains failed.
- Production identity: current enrollment and device records are held only in memory. No persistent identity, durable audit, or per-user device policy has been validated.
- Reliability: reconnection, timeout handling, concurrent requests and long-duration operation need separate stress and failure-injection tests.
- Deployment: no authorized cross-network HTTPS staging or cross-platform installation acceptance has been completed.
- Scope: full remote terminal and file-write capability is not included. Do not treat the preview as a replacement for the official remote-control product.

The review does not authorize public exposure or installation on customer devices.
