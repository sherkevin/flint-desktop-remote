# Remote backend decision and remaining release gate

Status: BLOCKED / not accepted. 2026-12-04.

## Required end-to-end product
A separately authorized Windows machine is paired to an independent account.
Claude Code on the controller can use the account's approved device operations,
with real results, revocation, account separation, and audit. The release must
be fully self-hostable, including the public relay, unless the owner explicitly
changes that requirement. A status acknowledgement or a directory-name listing
does not fulfill the remote-operation requirement.

## Verified existing implementation
Keep the product site, independent account console, device status, fixed
presence checks and scoped workspace-name listing. The last public listing
test succeeded in 1074 ms including polling; see status-preview-acceptance.md.
The actual second Windows machine and model-driven Claude Code remote-operation
test have not passed.

## Alternatives assessed
* Desktop Commander Remote: upstream documents a supported remote MCP connector
  and a device pairing flow, with filesystem, terminal and process operations.
  Its hosted service implementation is proprietary. It meets the immediate
  product workflow but not independent self-hosting.
  Source: https://github.com/desktop-commander/remote-desktop-commander
* MeshCentral: Apache-2.0 open-source remote management server, native account and
  device groups, web terminal and file management, native permission controls
  and MFA support. The upstream documentation describes native web and CLI
  administration, not an official native MCP integration.
  Sources: https://github.com/Ylianst/MeshCentral
  https://docs.meshcentral.com/meshcentral/
  https://docs.meshcentral.com/meshctrl/
* Community MCP adapters for remote management are not equivalent to audited,
  supported upstream integrations. No adapter has been accepted or installed.
  MeshCentral's October 23, 2026 release 1.3.1 warns of active exploitation
  and urges an upgrade. Popularity is not a security guarantee.
  Source: https://github.com/Ylianst/MeshCentral/releases

## Decision
Do not replace the deployed service with an unverified remote-execution
implementation. Stop treating further status-only features as progress toward
full parity. Do not enroll real customer machines, broaden the current
public interfaces, or disable customer security controls to pass a test.

The owner can retain the official remote service for its supported MCP
workflow, or choose native self-hosted remote management as an alternative
product scope. Neither choice, by itself, establishes a fully self-hosted
Desktop Commander Remote equivalent with Claude Code integration. If both
requirements remain mandatory, the missing independently reviewed execution
and authorization implementation is an explicit unresolved release gate.

No new production dependency or runtime change was made for this decision.
