# Non-Gmail providers

The workflow (audit -> plan -> execute -> verify) is identical; only the mechanics change.
No provider below has an XML-import equivalent, so filter creation is per-rule UI work -
tell the user upfront that this is slower than Gmail and agree on a scope that is worth
the clicking.

## Outlook / Microsoft 365 web

- Folders instead of labels: a message lives in exactly **one** folder. That removes the
  multi-label problem but forces a choice when two rules match, so order matters.
- Rules: Settings -> Mail -> **Rules**. Each rule: condition "From address includes" ->
  action "Move to folder". Rules run **top to bottom**, and **"Stop processing more
  rules"** is available - use it on specific rules placed above broad ones. That is the
  native fix for the subdomain trap; no exclusion terms needed.
- Two rules per correspondent still apply: one on domain/address, one on the name
  (condition "Subject or sender includes").
- Apply to existing mail: rules do **not** run retroactively. Do it by searching
  `from:domain.com` in the mailbox and moving the results in bulk, folder by folder.
- Blocking: Settings -> Mail -> Junk email -> Blocked senders and domains.

## Generic IMAP (Thunderbird, Apple Mail, etc.)

- Client-side rules only run while the client is open, so mail arriving on the phone is
  not sorted. Warn the user - if they read mail on several devices, server-side rules
  (provider webmail) are the only thing that behaves consistently.
- Thunderbird: Tools -> Message Filters, one filter per correspondent pair, and
  "Run Now" on existing folders for the retroactive pass.

## What to tell the user before starting on these

Be concrete about the tradeoff: on Gmail this is one import and a couple of minutes; here
it is roughly a minute of clicking per rule. Offer to cover only the top correspondents by
volume rather than everyone with 2+ emails, and let them decide.
