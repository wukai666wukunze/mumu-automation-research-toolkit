# Security policy

Automation Research Toolkit is an offline validation library. It is not a
credential manager, device controller, game client, or remote execution
service.

## Do not submit

Do not include any of the following in issues, pull requests, fixtures, or
attachments:

- passwords, API keys, access tokens, session cookies, or account exports;
- emulator serials, process dumps, private host paths, or live logs;
- APKs, IL2CPP dumps, proprietary binaries, or extracted vendor assets;
- screenshots or receipts that identify a real user account;
- instructions for bypassing access controls or changing a third-party service.

## Reporting a vulnerability

If you find a security problem in this repository, do not publish sensitive
details in a public issue. Contact the repository maintainer through the
private security channel configured on GitHub and include the smallest useful
reproduction. Please do not send credentials or live account data.

## Design principle

The library validates captured evidence but never claims that validation is a
substitute for authorization. Unknown, stale, or identity-mismatched input is
rejected by design.

