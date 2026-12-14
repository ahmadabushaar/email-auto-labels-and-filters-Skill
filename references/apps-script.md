# The Apps Script path (Gmail)

Use this when the plan has more than a handful of filters, or whenever existing mail needs
archiving as well as labelling. One run creates the labels, creates the filters, back-labels
old mail and archives it. The XML import cannot do that last part.

## Generate

```bash
python3 scripts/build_apps_script.py correspondents.json setup.gs
```

Flags: `--no-archive` keeps mail in the inbox (labels only); `--no-backfill` sets up the
filters for future mail without touching the archive.

## Walk the person through it

Four steps. Give them verbatim — people run this in their own browser, so vague directions
cost a round trip each:

1. Open **script.google.com** → **New project**. Delete the placeholder `myFunction` code,
   paste the script, press **Save** (the disk icon).
2. In the left sidebar next to **Services**, click **+**. Pick **Gmail API** from the list,
   leave the identifier as `Gmail`, click **Add**. *Without this the script cannot create
   filters at all* — plain Apps Script has no filter API, only the advanced service does.
3. Pick **setupAll** in the function dropdown at the top, press **Run**.
4. First run only: Google shows an authorisation screen. It is their own script in their own
   account, but the "unverified app" wording alarms people — tell them in advance they will
   see **Advanced → Go to <project name> (unsafe)**, and that this is Google's standard
   warning for any personal script, not a sign something is wrong.

The execution log at the bottom prints every label created, every filter created or skipped,
and the backfill counts. Read it back to them — it is the receipt for what happened.

## What it does and does not do

Creates labels that are missing. Creates filters that do not already exist, comparing the
query and target label, so re-running after adding correspondents only adds the new ones.
Back-labels and archives matching mail already in the mailbox.

It never deletes a label, a filter or a message. Broken filters still have to be removed
separately (Settings → Filters, or ask the person) — that stays manual on purpose, because
deleting someone's filters from a generated script is the kind of surprise this skill exists
to avoid.

## Limits worth stating up front

`BACKFILL_CAP` is 500 threads per query per run. A large mailbox will need the script run a
few times; each run picks up where the last stopped, because the backfill search excludes
threads that already carry the label. Apps Script also caps total runtime at roughly six
minutes for a consumer account — if it times out mid-way, that is expected, and re-running
continues safely.

Gmail search cannot anchor on the end of a domain, so a TLD-wide rule such as `from:(cn)`
relies on Gmail tokenising the address at the dots. That usually matches only the TLD, but
verify it against the real mailbox with a search before building the filter, rather than
assuming.

## When the script is the wrong tool

If the person will not run a script — some won't, and that's reasonable — fall back to the XML
import and plan a separate archive sweep (`in:inbox has:userlabels`). If they only need one or
two filters, just click them in; generating a script for that is overkill.
