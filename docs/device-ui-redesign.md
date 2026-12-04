# Device-first interface redesign

Date: 2026-12-04.

Reference: Desktop Commander Remote official setup guide:
https://desktopcommander.app/help/devices/connect-computer
and its dashboard workflow:
https://github.com/desktop-commander/remote-desktop-commander/blob/main/docs/SETUP.md

The benchmark separates Windows, macOS and Linux setup, prioritizes one
device-start command, and shows connected devices and last-seen state in
a single account dashboard.

Flint Remote now prioritizes the same information hierarchy without copying
third-party branding. The public product page provides OS tabs, a shared
inspectable status-client download, a platform-specific start command, and
account registration instructions. Developer-only local MCP setup is collapsed.

The authenticated console groups actual account-linked status registrations
by reported operating system, displays online counts and last-seen state,
offers OS filters and a primary Add Device action. Manual directory records
are visually separate and collapsed; they never count as connected devices.
The setup page preserves the chosen OS, provides copy controls and
displays one command with the corresponding shell instructions.

The OS-specific tabs select instructions; the same cross-platform status
client is downloaded. Device status is client-reported rather than hardware
attestation. No new remote execution permissions or endpoints were added.

Local checks: Node 17/17, Django 17/17, no schema changes, no Django check issues.
Browser and public deployment verification are recorded separately.
