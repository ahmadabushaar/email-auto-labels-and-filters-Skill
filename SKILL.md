---
name: "email-organizer"
description: "Organize any mailbox into labels/folders with automatic rules: per correspondent one label plus TWO rules - one on the sender domain or address, one on their name - applied retroactively, with new mail skipping the inbox. Covers companies and individual people alike: anyone the user has exchanged two or more emails with gets their own label. Provider-agnostic - Gmail automated via Apps Script or filter import, Outlook/Microsoft 365 and IMAP covered too. Use whenever the user asks to organize, sort, clean up or fix their email, inbox, labels, folders, filters or rules: \"رتبلي إيميلي\", \"نظملي البريد\", \"aufräumen\", \"Posteingang sortieren\", \"my inbox is a mess\", \"set up filters\", \"sort my inbox automatically\". Fits a mailbox never organized as well as one needing repair. Also for smaller jobs: auditing rules, bulk-removing wrong labels, diagnosing why mail gets several unrelated labels, archiving a labelled backlog, blocking spam senders.\n"
compatibility: A mail connector (read/search/label) and/or browser control. Gmail automation also wants a shell with Python for the generators. Everything degrades gracefully - see Phase 0.
---

# Email Organizer

Turn a mailbox into a self-sorting one. The end state: every correspondent the user actually
deals with - company or person - has one label and two rules, incoming mail skips the inbox and
lands under its label, old mail is labelled and archived, and nothing carries wrong or duplicate
labels.

This works from any starting point. A mailbox with no rules just needs building; one with an
existing setup gets audited first and repaired only where something is genuinely wrong. Do not
assume a mess exists.

**Nothing here is specific to one person or one account.** Read the actual mailbox you are given,
derive its correspondents, and reuse its own label names and language. Never carry assumptions
from a previous run into a new mailbox.

This is a **guided workflow with checkpoints**. It never bulk-modifies a mailbox before the user
has seen and approved the plan - the cost of a wrong rule is thousands of mislabelled messages,
and the cost of one question is a few seconds.

Answer in whatever language and register the user writes in. Keep interface terms in the
language of their mail client (Posteingang, Label, Filter, Archiv) rather than translating them,
since that is what they will see on screen.

## Phase 0 - Requirements intake (always first)

Establish the environment and the rules before touching anything. Ask in one round - use the
structured-question tool if available - rather than interrogating step by step:

1. **Provider**: Gmail, Outlook/Microsoft 365, or something else? This decides the whole toolchain,
   and the mechanics differ enough that guessing wastes the session.
2. **What is connected**: a mail connector, browser control, both, neither? Test the connector's
   *write* access early with one harmless call (label a single thread) - connector grants are
   often read-only, and finding that out mid-run means re-planning. State capability limits
   plainly; a common one is that mail connectors can read, search and label but cannot create or
   delete rules, which then need Apps Script, a rule import, or the browser.
3. **Sorting rules** - propose these defaults, ask what they want changed:
   - A correspondent earns a label + rules only at **2 or more emails** exchanged. A single email
     is skipped: a label per one-off sender produces a sidebar nobody can read, which is the
     failure this threshold exists to prevent.
   - The threshold covers **companies and individual people alike**. Someone the user has
     exchanged two or more mails with - a lawyer, a caseworker, a friend, a supplier's rep -
     deserves their own label as much as a company does.
   - **Two rules** per correspondent, the first differing by type:
     - **Company** → rule 1 on the sender **domain(s)**, rule 2 on the **company name** (sender
       name or subject). Both, because large senders rotate domains while a name-only rule
       over-matches.
     - **Person** → rule 1 on their **full email address(es)**, rule 2 on their **name**. Never a
       domain rule for someone on a shared provider (gmail.com, outlook.com, gmx.de, yahoo.com):
       it would swallow a large share of the mailbox. Someone on their own company domain is a
       judgement call - fine if they are the only contact there, use addresses if colleagues
       write too.
   - New mail **skips the inbox**. Confirm it; some people want everything to stay visible.
   - Spam-folder senders get blocked; obvious newsletter junk gets unsubscribed.
4. **Scope**: default to the **whole mailbox** - all folders, all history, sent included. Sent
   matters because mail the user wrote to someone counts toward that person's total. Narrow only
   on request.

Decide person-vs-company from the address shape and the content, not the domain alone:
`firstname.lastname@` with a human signature means person; `info@ noreply@ service@ team@` means
company. When it is genuinely ambiguous, ask - misclassifying here is what produces rules that
over-match.

## Phase 1 - Audit (read-only)

- List every label/folder with counts.
- Read the full existing rule list. On a long list, extract the text rather than reading
  screenshots.
- **Check for faults without assuming any exist.** A mailbox may have no rules at all, or a
  perfectly healthy set - note that and move on to building. When faults do exist, the recurring
  ones are catalogued in `references/gmail.md` ("Traps"). The highest-yield check: a rule whose
  condition is the user's **own address**, which matches every sent message and sprays its label
  across unrelated threads. Mail carrying several unrelated labels at once is usually that one
  cause, not several problems.
- Inventory unlabelled mail. Group senders **two ways**: by domain (companies) and by individual
  address (people on shared providers, and any human correspondent). Count both directions - mail
  the user *sent* counts toward that correspondent even if they never replied.
- Learn the account's naming style from its existing labels (language, accents, casing) and reuse
  those names **character for character**. Inventing an ASCII variant of a name that already
  exists creates a duplicate label and splits the mail between them.

## Phase 2 - Present the plan, invite changes

Show the user, briefly and concretely:

- What the audit found: how many rules exist, whether any are faulty. If nothing is broken, say
  so plainly rather than manufacturing problems - "your existing rules look healthy, so this is
  purely additive" is a good finding.
- Only if faults exist: which rules will be deleted (quote their conditions) and which labels get
  cleaned, with counts.
- The correspondent table: label, type (company / person), domains or addresses, name variants,
  emails found, and which entries are new. Keep people visually separate from companies so a
  misclassification is obvious at a glance.
- Conflicts you detected and the exclusions that fix them (see "Traps").
- What happens to the leftovers: single-email senders stay unlabelled, spam gets blocked.

Then ask plainly whether they want anything changed, and wait. Incorporate edits, then execute.

## Phase 3 - Execute

If the audit found faults, clean before building - repairing afterwards means the new rules
immediately re-apply the labels you just stripped. With no faults, go straight to step 3.

1. Delete the broken rules.
2. Bulk-remove wrong labels using searches with safety exclusions, e.g.
   `label:X -realdomain.example -otherlegitparty`. **Verify the result list before mass-applying**
   - one sampled page tells you whether you are about to strip a label off something important.
3. Build the rules. On Gmail, **generate rather than click**: 100+ rules by hand is thousands of
   clicks.
   - **Gmail, preferred** - `scripts/build_apps_script.py correspondents.json setup.gs`, then walk
     the user through running it. This is the only path that also **archives** the existing
     backlog, because "skip the inbox" is a delivery-time action that cannot apply to mail already
     delivered. See `references/apps-script.md`.
   - **Gmail, alternative** - `scripts/build_filters.py correspondents.json mailFilters.xml` and
     import it, for a smaller job or someone who would rather not run a script. Remember it
     cannot archive the backlog; plan a sweep.
   - **Other providers** - `references/other-providers.md`.
4. Block or unsubscribe spam senders per the agreed rules.

## Phase 4 - Verify

- Re-count labels and compare against the plan. Counts lag while retroactive labelling runs in the
  background, so re-check rather than concluding it failed.
- Spot-check the outcome: mail from two or three correspondents now carries exactly one correct
  label, and a recent sent message carries no company label. If the user reported a specific
  symptom at the start, re-check that one explicitly.
- Check the inbox for labelled mail that was never archived (`in:inbox has:userlabels` on Gmail)
  and sweep it - otherwise the user's first reaction will be "the filters didn't work".
- Look for duplicate labels created by a name mismatch; merge if found.
- Report what changed, with before/after counts, and what was deliberately left alone.

## Bundled resources

- `scripts/build_apps_script.py` - correspondents.json → a Google Apps Script that creates labels
  and filters, back-labels and archives, and is safe to re-run. Read its docstring first.
- `scripts/build_filters.py` - correspondents.json → Gmail `mailFilters.xml` for import. Same
  input format; refuses to build a domain rule for a person on a shared provider.
- `references/apps-script.md` - generating, running and explaining the script, plus its limits.
- `references/gmail.md` - Gmail specifics: capability map, reading and deleting filters, bulk
  label operations, archiving a labelled backlog, verification queries, and the recurring traps
  (own-address rule, shared-parent-domain overlap, over-broad name rules, duplicate labels).
- `references/other-providers.md` - Outlook/Microsoft 365 and IMAP-client equivalents.
