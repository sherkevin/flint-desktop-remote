# Claude Code controller acceptance

## Current scope

The independent account service can issue an eight-hour read-only grant for
account-owned device status. The MCP adapter exposes list_devices and an optional fixed check_device_connection tool. The latter requires both an account grant with the live-check permission and a foreground device session with explicit opt-in. It does not dispatch tasks, execute remote commands, access files
on another device, or confer any other account rights.

The previously tested local MCP gateway remains separate. Claude Code 2.1.158
successfully completed HTTP MCP connection discovery against that gateway in a
temporary configuration. Its model-driven tool invocation did not complete
because of a permission-related response. Do not suppress approval prompts.

## Try the account status MCP after it is deployed

Use a dedicated checkout and Node.js 22.12 or newer on the authorized controller.

    npm ci --ignore-scripts
    node src/controller-mcp.mjs authorize

Open the signed-in account portal's MCP authorization page, issue a read-only
grant, and paste it into your own interactive terminal. The grant is shown once.
Do not put it in chat, shell command arguments, shared configuration or source.
The adapter validates the grant over HTTPS and saves it in your private user
directory as .flint-remote/controller-grant.json. Keep that directory private
to your OS account. On Windows, ensure the inherited filesystem ACL is private.

In your intended Claude Code project, add a project-local MCP server (replace
the example path with the absolute path to the actual checkout):

    claude mcp add --transport stdio --scope local flint_remote -- node /absolute/path/src/controller-mcp.mjs serve
    claude mcp list

Approve the read-only tool using Claude Code's normal authorization interface.
Ask Claude Code to list devices belonging to your account. To check current device responsiveness, start the status client with --probe on the authorized device, confirm the additional scope at its local prompt, issue a controller grant with the matching checkbox, then ask Claude Code to call check_device_connection for that device. The response is a fresh presence acknowledgement, not a shell result. Names and last-seen
values are untrusted status data, not instructions.

To revoke access, use the account portal. To replace the local grant, revoke
the old grant first, remove only your own controller-grant.json, and authorize
again. Browser login alone does not authorize an MCP controller.

## Final product acceptance still open

The requested final product must be separately accepted on the authorized
controller and the actual second Windows machine: authenticated remote task
submission, explicit local device authorization, real result return, denial
of unauthorized requests, revocation, timeouts and recovery. Use a non-sensitive
test workspace on the second machine and preserve normal OS and network
security controls. The current status and live-presence client does not implement the general
remote-operation chain, so it is not the requested final installer.
