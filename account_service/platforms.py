"""Shared display metadata. The client still reports its actual OS family."""
PLATFORMS = (
    {"name": "Windows", "slug": "windows", "shell": "PowerShell", "command": r"node .\status-client.mjs"},
    {"name": "macOS", "slug": "macos", "shell": "终端", "command": "node ./status-client.mjs"},
    {"name": "Linux", "slug": "linux", "shell": "终端", "command": "node ./status-client.mjs"},
    {"name": "Other", "slug": "other", "shell": "终端", "command": "node ./status-client.mjs"},
)

def selected_platform(value, default="all"):
    return value if value in {p["slug"] for p in PLATFORMS} else default
