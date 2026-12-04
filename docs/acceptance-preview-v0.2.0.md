# Flint Remote v0.2.0 preview acceptance

## Decision

Accept the website and the scoped, read-only local evaluation release. Reject production acceptance of the complete remote administration product: online accounts, public relay and full tool parity are not implemented.

Release: https://github.com/sherkevin/flint-desktop-remote/releases/tag/v0.2.0-preview.1
Source revision: a8ef3f86b69aee1c71f17616c36b9ebc388f0ec3

## Evidence (2026-12-04)

| Gate | Result |
|---|---|
| Linux baseline test suite | 10/10 passed |
| Windows clean checkout, Node.js 24.13.0 | npm ci and 10/10 tests passed |
| Windows actual upstream 0.3.4, Node.js 24.13.0 | 10/10 passed, normal process exit |
| Linux/macOS actual upstream GitHub CI at source revision | both passed |
| Windows Node.js 22 GitHub actual upstream | not accepted; job remained in progress at inspection |
| Linux device package CI | build and doctor smoke test passed |
| Public website | HTTP 200 and desktop/narrow viewport rendering |
| Responsive browser layout | 1440, 768, 390, 320 CSS pixels; no horizontal overflow |
| Local management page real browser | invalid token rejected, valid admin token accepted, enrollment, synthetic device list, revoke, rejected revoked credential, logout, no JS errors, no persistent browser token storage |
| Account-bound online management | not implemented |
| Public cross-network operation | not implemented/accepted |
| Complete remote command/file-write parity | not implemented |
| Production security review, durability and load tests | not accepted |

The browser dashboard test uses a temporary local gateway and synthetic device, not a real online account. The release is not a replacement for a production remote administration service.

## Distribution

Archive: flint-remote-device-preview-0.2.0.tgz
Bytes: 17628
SHA-256: a411fc83a8278dfdf0a4a006ca5f39c8b964428a152d7413b87b7d3098be5f0a

The GitHub release asset digest matched the downloaded CI artifact. Direct dependencies are pinned. The archive does not include a transitive dependency lock; it is unsigned and is not represented as a fully reproducible production installer.

Product website: https://flintw.com/tools/flint-remote/
Tools index: https://flintw.com/tools/
