# Verification

## Automated acceptance

- Official MCP SDK tool discovery and calls.
- Read-only tool invocation against a synthetic fixture, using the actual local Desktop Commander engine when configured.
- Expiring single-use enrollment, credential role isolation, path argument rejection, device revocation, and absence of device tokens from audit events.
- HTTPS required for non-loopback client URLs. The gateway itself is loopback-only.

The original integration was run on Linux with the installed Desktop Commander 0.3.4 engine and Node 20.20.2. It passed; however, the upstream package declares Node 22.12+ as its supported minimum. The supported install path must be validated on that runtime.

This is not a production safety audit. Cross-network deployment, production authentication, arbitrary execution, Windows/macOS parity and endpoint-security acceptance are not claimed.

## Device lifecycle follow-up

Linux baseline and real-engine regression: 7/7 tests passed in each suite. Device disconnect invalidates its own authorization; disconnected or revoked records release capacity. The real-engine matrix workflow is separate from the synthetic CI workflow; a green synthetic workflow alone does not establish real-engine portability.
