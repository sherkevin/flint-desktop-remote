# Requirements and acceptance

Goal: an independent, consent-based workspace inspection MCP service, with simple foreground device connection and no vendor-cloud dependency. The preview is restricted to isolated same-host tests.

| Gate | Acceptance | Preview status |
|---|---|---|
| D01 | Pin and document open-source execution and MCP SDK dependencies | Implemented |
| D02 | Standard MCP tool discovery, real directory-listing result | Verified on Linux |
| D03 | Single-use enrollment, role-separated credentials, explicit device consent and revocation | Verified in integration |
| D04 | Simple documented CLI, supported runtime and package installation | In validation |
| D05 | Independent review of locally enforced expanded operation permissions | Open |
| D06 | Authorized cross-network HTTPS staging, durable identity, platform validation and audit | Open |

No public command execution, customer deployment, endpoint-security bypass, or modification of third-party services is included in this preview.
