# Security policy

## What Token Tree can and cannot do

- It makes **no network requests**; its manifest declares no hosts.
- It runs **only its own `engine/` code**, with your local `python3 -I`, a 15-second timeout,
  and a small JSON request containing usage numbers.
- It stores three values in Claude Code's local plugin store: a tree shape number, whether you
  hid it, and the last 5-hour reading (a percentage and a reset time).
- It reads the usage figures Claude Code reports, and nothing else from your session.

## Supported versions

Security fixes go into the latest release.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Instead, use GitHub's private
reporting: on the repository page, open the **Security** tab and choose
**Report a vulnerability**.

Include what you found, how to reproduce it and what impact you expect. You can expect a first
reply within a week. Once a fix is released, you'll be credited in the changelog unless you'd
rather not be.
