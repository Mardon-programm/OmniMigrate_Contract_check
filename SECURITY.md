# Security policy

## Supported versions

Only the latest tagged release receives fixes.

## Reporting a vulnerability

Do **not** file a public issue for a security problem. Message
[@mari_programm on Telegram](https://t.me/mari_programm) with:

- affected version or commit;
- a minimal reproduction (command + files);
- impact you observed.

You should get an acknowledgement within 72 hours. We will agree a disclosure
date before publishing a fix. Please do not test against third-party
repositories or production systems.

## Scope

This repo contains a local, stdlib-only checker. It never sends code anywhere.
Report anything that makes a shrinking migration pass with exit `0`, or that
lets a policy weaken the `0.75` floor / symbol-deletion protection.
