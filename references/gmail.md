# Gmail procedures and traps

## Capability map (establish this before promising anything)

| Task | Tool | Notes |
|---|---|---|
| List labels + counts | Gmail connector `list_labels` | Counts lag minutes after bulk ops |
| Search / sample threads | connector `search_threads` | `resultCountEstimate` caps around 201 — never quote it as a total |
| Create / delete / rename label | connector `create_label` / `delete_label` / `update_label` | Renaming keeps filters pointed at the label |
| Add / remove label on threads | connector `label_thread` / `unlabel_thread`, else browser | Some connector grants are read-only — test one call early |
| Archive a thread | `unlabel_thread` with `INBOX` | The connector can archive even when it cannot touch filters |
| **Create / delete filters** | **Apps Script, XML import, or browser** | The Gmail API settings scope is usually not granted to connectors. Say so plainly. |
| 20+ filters at once | **Apps Script** (preferred) or XML import | Clicking them in is thousands of clicks. Never do that. |

Probe the connector's write access early with one harmless call (label a single thread) rather
than discovering mid-run that half the plan is impossible.

## Choosing a delivery path

**Apps Script** is the strongest option and the default for anything beyond a handful of
filters. One script creates labels, creates filters, back-labels old mail *and archives it* —
the last part matters because `shouldArchive` is a delivery-time action, so neither the XML
import nor the filter UI can archive mail that already arrived. It is also idempotent and
re-runnable. Cost: the person pastes it into script.google.com and authorises it once.

**XML import** suits 5–30 filters when the person would rather not run a script. It creates
labels and filters and can back-label, but cannot archive existing mail, so plan a separate
archive pass. Expect a `Ein Fehler ist aufgetreten` banner on large imports — it is usually
cosmetic; verify by counting the filters afterwards rather than trusting the banner.

**Browser clicking** is for one or two filters, or for deleting broken ones.

See `apps-script.md` for the generator and the full walkthrough.

## Reading the existing filters

Go to `https://mail.google.com/mail/u/0/#settings/filters`. Do not screenshot-read a long
list; extract the text:

```js
[...document.querySelectorAll('tr')]
  .filter(r => r.innerText.includes('Übereinstimmung mit') || r.innerText.includes('Matches'))
  .map(r => r.innerText.replace(/\s+/g,' '))
```

The UI language follows the account, so match on both strings, or on the row shape instead.

## Trap 1 — the own-address filter

A filter whose condition is the mailbox owner's own address matches **every sent message** and
stamps its label on the whole thread, including later replies. The symptom people describe is
"all my new mail gets the same two or three labels".

```
from:(owner@example.com)  ->  apply label "SomeCompany"     # delete on sight
```

Search the filter list for the owner's own address before anything else. In a mailbox showing
this symptom, deleting these few filters usually explains almost all of it, and the rest of
the cleanup is just removing the labels they sprayed.

## Trap 2 — the shared-parent-domain trap

Gmail runs **every** matching filter; there is no "stop processing". So a broad domain filter
silently swallows every label built on a subdomain of it:

```
from:(portal.example)              -> "Portal"
from:(insurance.portal.example)    -> "Insurer A"     # also matches the first filter
from:(energy.portal.example)       -> "Utility B"     # also matches the first filter
```

Mail from the subdomains ends up with two labels. Fix by excluding the children from the parent:

```
from:(portal.example) -from:(insurance.portal.example) -from:(energy.portal.example)
```

Comparison portals, marketplaces and corporate groups are where this shows up. Whenever two
labels share a registrable domain, check for it.

## Trap 3 — over-broad name filters

The name filter is what catches a sender that rotates domains, but a company name that is also
a common word, or that appears in *other* companies' mail, over-matches. A payment provider's
"linked with <BigTech> Pay" notices will land under the BigTech label; delivery-failure
bounces from the mail provider land under the provider's label.

Before committing a name filter, run its query as a search and look at what comes back:

```
from:("Name") OR subject:("Name")
```

If the hits include mail from unrelated senders, drop the name filter for that company and
rely on the domain filter — big platforms rarely change domains, so they lose nothing. Keep
name filters for senders that genuinely rotate domains (large marketplaces often use hundreds).

## Trap 4 — duplicate labels from import

Both the XML import and Apps Script create label names **verbatim**. Writing an ASCII
transliteration when the account has an accented or non-Latin original (`Muenchen` vs
`München`, `Buero` vs `Büro`) silently creates a second label and splits the mail across both.
Copy existing label names character for character from `list_labels`.

To merge afterwards: apply the survivor label to the loser's threads, `delete_label` the loser,
then `update_label` to correct the survivor's name. Filters follow a rename automatically.

## Bulk label removal

Build a search isolating the wrongly-labelled mail, with exclusions protecting the real threads:

```
label:<Label> -<real domain> -<other legitimate party> -<case-specific keyword>
```

Gmail's `-term` excludes on full text, which errs in the safe direction: it keeps anything that
even mentions the real party.

**Sample the result set through the connector before mass-applying.** One page of
`search_threads` with the same query tells you whether you are about to strip a label off
something that matters.

Then, per page of 100:

1. Click the header select-all checkbox (page-only selection). Do **not** click "select all
   conversations that match this search" — with that selection Gmail cannot show per-label
   state, so the label checkbox only cycles indeterminate → checked and you can never *uncheck* it.
2. Open the Labels menu (tag icon). If the toolbar is collapsed to a `⋮`, switch to the
   expanded toolbar once — the submenu-on-hover does not open reliably under automation.
3. Click the target label so it goes from checked to **unchecked**, then verify in the DOM
   before applying. `aria-checked="true"` with the mixed-state class means *some* threads have
   it, not all:

```js
[...document.querySelectorAll('[role="menuitemcheckbox"]')]
  .filter(e => e.offsetParent)
  .map(e => ({t: e.innerText.trim(), c: e.getAttribute('aria-checked'), mixed: /Ky-Jp/.test(e.className)}))
```

   Only the label you intend to change may read `c:"false", mixed:false`. Everything else must
   stay `mixed:true`.
4. Click Apply. Locate it by element reference, not by remembered coordinates — the menu shifts
   as you interact with it, and a stale coordinate lands on "Create new" and makes a junk label.
5. Read the toast. If it did something unintended, hit Undo immediately — the link lives only a
   few seconds, and the undo can be partial, so verify counts either way.

Repeat until the search returns nothing. If the connector can write labels, prefer doing this
through `unlabel_thread` per thread: slower per item, but no UI state to get wrong.

## Archiving mail the filters already labelled

`shouldArchive` only fires on delivery. After any retroactive labelling, old mail keeps its
`INBOX` label and the person will ask why their inbox is still full. Either use Apps Script
(which archives as it labels) or sweep afterwards:

```
in:inbox has:userlabels
```

and remove `INBOX` from each result. Leave anything still awaiting the person's action.

## Verification queries

```
label:<Label> -<its real domains>   # should return nothing
in:sent newer_than:3d               # fresh sent mail should carry no company label
in:inbox has:userlabels             # labelled mail still sitting in the inbox
has:nouserlabels -in:sent           # what is still unsorted
```
