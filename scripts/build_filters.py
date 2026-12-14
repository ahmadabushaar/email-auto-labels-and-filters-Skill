#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build a Gmail-importable mailFilters.xml from a correspondents.json file.

Usage:
    python3 build_filters.py correspondents.json mailFilters.xml [--no-archive]

correspondents.json format (list of objects). Two shapes, distinguished by "type":

COMPANY - matched by domain, because a company sends from many addresses:
  {
    "type": "company",
    "label": "Amazon",
    "domains": ["amazon.de", "amazon.com"],   # -> filter 1: from:(d1 OR d2)
    "names": ["Amazon"],                      # -> filter 2: {from:("N") subject:("N")}
    "exclude": []                             # domains belonging to ANOTHER label
  }

PERSON - matched by full address, because their provider is shared with everyone else:
  {
    "type": "person",
    "label": "Jane Doe",
    "addresses": ["jane.doe@provider.example"],   # -> filter 1: from:(a1 OR a2)
    "names": ["Jane Doe"],                        # -> filter 2: name match
    "exclude": []
  }

Why two filters each: one anchor that is precise (domain / address) and one that is
resilient (the name), because big senders rotate domains and people change addresses.

NEVER give a person a "domains" entry on a shared provider (gmail.com, gmx.de, web.de,
hotmail.com, outlook.com) - it would label half the mailbox. The script refuses to do
this and will raise an error, because silently producing such a filter is far worse
than failing loudly.

Other traps learned the hard way:
- Reuse the account's EXACT existing label names, accents and non-Latin scripts included.
  The import creates labels verbatim, so an ASCII transliteration of a name that already
  exists ("Muenchen" when the account has "München") produces a DUPLICATE label that then
  has to be merged by hand.
- shouldArchive=true == "skip the inbox". Pass --no-archive to keep mail in the inbox.
  Note this only affects mail that arrives LATER; it cannot archive mail already delivered.
  To archive the existing backlog too, use build_apps_script.py instead.
"""
import html, json, sys

SHARED_PROVIDERS = {
    "gmail.com", "googlemail.com", "gmx.de", "gmx.net", "web.de", "hotmail.com",
    "outlook.com", "outlook.de", "yahoo.com", "yahoo.de", "icloud.com", "me.com",
    "aol.com", "t-online.de", "freenet.de", "mail.ru", "protonmail.com", "proton.me",
}

ENTRY = """  <entry>
    <category term='filter'></category>
    <title>Mail Filter</title>
    <id>tag:mail.google.com,2008:filter:{fid}</id>
    <updated>2026-01-01T00:00:00Z</updated>
    <content></content>
    <apps:property name='hasTheWord' value='{query}'/>
    <apps:property name='label' value='{label}'/>
{archive}    <apps:property name='sizeOperator' value='s_sl'/>
    <apps:property name='sizeUnit' value='s_smb'/>
  </entry>
"""


def esc(s):
    return html.escape(s, quote=True)


def anchors_for(c):
    """Return (list_of_from_terms, kind) for the precise first filter."""
    kind = c.get("type", "company")
    if kind == "person":
        addrs = c.get("addresses") or []
        if c.get("domains"):
            bad = [d for d in c["domains"] if d.lower().lstrip("@") in SHARED_PROVIDERS]
            if bad:
                raise ValueError(
                    "%s: person entries must not use a shared-provider domain %s - "
                    "list their full address(es) under \"addresses\" instead."
                    % (c.get("label", "?"), bad)
                )
            addrs = addrs + c["domains"]
        if not addrs:
            raise ValueError("%s: person entry needs \"addresses\"" % c.get("label", "?"))
        return addrs, kind
    return c.get("domains", []), kind


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    archive = "--no-archive" not in sys.argv
    arch_line = "    <apps:property name='shouldArchive' value='true'/>\n" if archive else ""

    correspondents = json.load(open(src, encoding="utf-8"))
    entries, fid, people, companies = [], 1, 0, 0

    for c in correspondents:
        label = c["label"]
        excl = c.get("exclude", [])
        anchors, kind = anchors_for(c)
        people += kind == "person"
        companies += kind == "company"

        if anchors:
            q = "from:(" + " OR ".join(anchors) + ")"
            for x in excl:
                q += " -from:(%s)" % x
            entries.append(ENTRY.format(fid=fid, query=esc(q), label=esc(label), archive=arch_line))
            fid += 1

        names = c.get("names", [])
        if names:
            parts = []
            for n in names:
                parts += ['from:("%s")' % n, 'subject:("%s")' % n]
            q = "{" + " ".join(parts) + "}"
            for x in excl:
                q += " -from:(%s)" % x
            entries.append(ENTRY.format(fid=fid, query=esc(q), label=esc(label), archive=arch_line))
            fid += 1

    xml = ("<?xml version='1.0' encoding='UTF-8'?>\n"
           "<feed xmlns='http://www.w3.org/2005/Atom' xmlns:apps='http://schemas.google.com/apps/2006'>\n"
           "  <title>Mail Filters</title>\n" + "".join(entries) + "</feed>\n")
    open(dst, "w", encoding="utf-8").write(xml)
    print("filters: %d | companies: %d | people: %d | -> %s"
          % (len(entries), companies, people, dst))


if __name__ == "__main__":
    main()
