# Claude Code controller acceptance

## Current scope

The independent account service can issue an eight-hour read-only grant for
account-owned device status. The MCP adapter exposes list_devices, an optional fixed check_device_connection tool, and an optional list_workspace names-only tool. The latter requires both an account grant with the live-check permission and a foreground device session with explicit opt-in. It does not execute remote commands, read file contents, write files, or confer any other account rights.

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


## Optional shared test directory

On a device you own or have permission to manage, create or select a dedicated
non-sensitive test folder. Start the foreground client with the local path:

    node status-client.mjs --workspace LOCAL_TEST_DIRECTORY

Inspect the displayed path and sample listing before agreeing to share.
The controller grant must also enable the separate shared-directory checkbox.
Then call list_workspace with the device ID only. Each call obtains a fresh,
non-recursive listing of up to 32 immediate names and their file/directory type.
Dot-prefixed entries, symlinks and unsupported entries are omitted. Other
platform-specific hidden attributes are not detected. No absolute path or
file content is transmitted. The client does not implement a filesystem sandbox:
the selected directory must not contain confidential names.

Requests expire after 20 seconds. The server clears the current result after
delivery, disconnect, or revocation. An expired result is inaccessible and
is cleared during polling/cleanup. Temporary SQLite data or backups may retain
historical bytes, so this is not a guarantee of secure deletion. Neither
this tool nor the connectivity check implements arbitrary remote operations.
