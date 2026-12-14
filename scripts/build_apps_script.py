#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
correspondents.json -> a Google Apps Script the user pastes into script.google.com.

Usage:
    python3 build_apps_script.py correspondents.json setup.gs [--no-archive] [--no-backfill]

Why this exists rather than only the XML import: Gmail's "skip the inbox" is a
DELIVERY-TIME action, so neither the XML import nor the filter UI can archive mail that
already arrived. People notice immediately - "the filters worked but my inbox is still
full". This script creates the labels, creates the filters, AND sweeps the existing mail
(label + archive) in one run.

It is idempotent: re-running skips labels and filters that already exist, so it is safe to
run again after adding correspondents.

Input format: identical to build_filters.py - see its docstring. Each entry is
  {"type": "company", "label": ..., "domains": [...], "names": [...], "exclude": [...]}
  {"type": "person",  "label": ..., "addresses": [...], "names": [...], "exclude": [...]}

What the user does:
  1. script.google.com -> New project -> paste -> Save
  2. Services (+) -> add "Gmail API" (identifier: Gmail) -> Add
  3. Run `setupAll` -> authorise when prompted
  4. Watch the execution log; it prints every label, filter and sweep

The Gmail advanced service is required because plain GmailApp cannot create filters.
"""
import json
import sys

# Reuse the exact query-building logic so the two delivery paths can never drift apart.
from build_filters import SHARED_PROVIDERS, anchors_for  # noqa: E402


def queries_for(c):
    """Return [(kind, gmail_query), ...] for one correspondent."""
    out = []
    excl = c.get("exclude", [])
    suffix = "".join(" -from:(%s)" % x for x in excl)

    anchors, _kind = anchors_for(c)
    if anchors:
        out.append(("anchor", "from:(" + " OR ".join(anchors) + ")" + suffix))

    names = c.get("names", [])
    if names:
        parts = []
        for n in names:
            parts += ['from:("%s")' % n, 'subject:("%s")' % n]
        out.append(("name", "{" + " ".join(parts) + "}" + suffix))
    return out


TEMPLATE = r'''/**
 * Mailbox organiser - generated, safe to re-run.
 *
 * Setup:
 *   1. Services (+) in the left sidebar -> add "Gmail API" (identifier: Gmail)
 *   2. Run setupAll() and authorise when asked
 *
 * setupAll() does three things per correspondent:
 *   - creates the label if missing
 *   - creates each filter if an identical one does not already exist
 *   - %(SWEEP_DOC)s
 *
 * Nothing is deleted. To undo a label, remove it in Gmail; to undo a filter,
 * delete it under Settings -> Filters.
 */

// label -> list of Gmail search queries
var PLAN = %(PLAN)s;

var ARCHIVE_ON_DELIVERY = %(ARCHIVE)s;  // "skip the inbox" on future mail
var BACKFILL            = %(BACKFILL)s; // label (and archive) mail that already arrived
var BACKFILL_CAP        = 500;          // max threads touched per query per run

function setupAll() {
  var existing = listExistingFilters_();
  var madeLabels = 0, madeFilters = 0, touched = 0;

  Object.keys(PLAN).forEach(function (labelName) {
    var label = ensureLabel_(labelName);
    if (label.created) { madeLabels++; Logger.log('label created: %%s', labelName); }

    PLAN[labelName].forEach(function (query) {
      if (createFilter_(labelName, label.id, query, existing)) {
        madeFilters++;
        Logger.log('filter created: %%s  ->  %%s', query, labelName);
      } else {
        Logger.log('filter exists : %%s', query);
      }
      if (BACKFILL) touched += backfill_(labelName, query);
    });
  });

  Logger.log('--- done: %%s new labels, %%s new filters, %%s threads touched ---',
             madeLabels, madeFilters, touched);
}

/** Archive anything that already carries one of our labels but is still in the inbox. */
function archiveLabelledInbox() {
  var n = 0;
  Object.keys(PLAN).forEach(function (labelName) {
    var q = 'in:inbox label:"' + labelName + '"';
    var threads = GmailApp.search(q, 0, BACKFILL_CAP);
    for (var i = 0; i < threads.length; i += 100) {
      var batch = threads.slice(i, i + 100);
      GmailApp.moveThreadsToArchive(batch);
      n += batch.length;
    }
  });
  Logger.log('archived %%s threads that were labelled but still in the inbox', n);
}

// ---------------------------------------------------------------- helpers

function ensureLabel_(name) {
  var all = Gmail.Users.Labels.list('me').labels || [];
  for (var i = 0; i < all.length; i++) {
    if (all[i].name === name) return { id: all[i].id, created: false };
  }
  var made = Gmail.Users.Labels.create(
    { name: name, labelListVisibility: 'labelShow', messageListVisibility: 'show' }, 'me');
  return { id: made.id, created: true };
}

function listExistingFilters_() {
  var res = Gmail.Users.Settings.Filters.list('me');
  return (res.filter || []).map(function (f) {
    return ((f.criteria && f.criteria.query) || '') + '||' +
           (((f.action && f.action.addLabelIds) || []).join(','));
  });
}

function createFilter_(labelName, labelId, query, existing) {
  var key = query + '||' + labelId;
  if (existing.indexOf(key) !== -1) return false;

  var action = { addLabelIds: [labelId] };
  if (ARCHIVE_ON_DELIVERY) action.removeLabelIds = ['INBOX'];

  Gmail.Users.Settings.Filters.create(
    { criteria: { query: query }, action: action }, 'me');
  existing.push(key);
  return true;
}

function backfill_(labelName, query) {
  var label = GmailApp.getUserLabelByName(labelName);
  if (!label) return 0;

  // -label: keeps each run cheap: only threads not already carrying it.
  var threads = GmailApp.search(query + ' -label:"' + labelName + '"', 0, BACKFILL_CAP);
  var n = 0;
  for (var i = 0; i < threads.length; i += 100) {
    var batch = threads.slice(i, i + 100);
    label.addToThreads(batch);
    if (ARCHIVE_ON_DELIVERY) GmailApp.moveThreadsToArchive(batch);
    n += batch.length;
  }
  if (n) Logger.log('  backfilled %%s threads -> %%s', n, labelName);
  return n;
}
'''


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    archive = "--no-archive" not in sys.argv
    backfill = "--no-backfill" not in sys.argv

    correspondents = json.load(open(src, encoding="utf-8"))

    plan, n_queries = {}, 0
    for c in correspondents:
        label = c["label"]
        qs = [q for _kind, q in queries_for(c)]
        if not qs:
            continue
        plan.setdefault(label, []).extend(qs)
        n_queries += len(qs)

    sweep_doc = ("labels and archives mail that already arrived"
                 if backfill and archive else
                 "labels mail that already arrived" if backfill else
                 "leaves existing mail untouched")

    script = TEMPLATE % {
        "PLAN": json.dumps(plan, indent=2, ensure_ascii=False),
        "ARCHIVE": "true" if archive else "false",
        "BACKFILL": "true" if backfill else "false",
        "SWEEP_DOC": sweep_doc,
    }
    open(dst, "w", encoding="utf-8").write(script)
    print("labels: %d | filters: %d | archive: %s | backfill: %s | -> %s"
          % (len(plan), n_queries, archive, backfill, dst))


if __name__ == "__main__":
    main()
