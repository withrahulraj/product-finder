#!/usr/bin/env python3
"""Tamper-evident work journal shared by the pipeline skills.

Every line this tool writes carries the machine's real UTC time and is chained
to the line before it with a SHA-256 hash, so a journal that was typed by hand,
back-dated, re-ordered or edited afterwards fails `verify`. Phases and items
(products, pages) cannot be closed before their time floor, and the run cannot
be finished before every phase is closed and the run floor has passed.

The floors come from worklog_profile.json next to this script (one profile per
skill). The skill's validator reads the journal and cross-checks it against the
run's output files: every research URL and timestamp in the output must match
a page this journal recorded.

Usage:
    worklog.py start       JOURNAL --target "niche / store / URL" --items N
    worklog.py phase-start JOURNAL P1
    worklog.py page        JOURNAL --url URL --found "what you saw on the page" [--item SKU] [--tag demand]
                           [--snapshot saved-page.html|.txt] [--fetch]
    worklog.py note        JOURNAL --text "decision or observation" [--item SKU]
    worklog.py item-start  JOURNAL SKU
    worklog.py item-end    JOURNAL SKU
    worklog.py phase-end   JOURNAL P1
    worklog.py status      JOURNAL
    worklog.py finish      JOURNAL
    worklog.py verify      JOURNAL [--items N]

--snapshot keeps a copy of the page you read (save the page from your browser
as HTML or text). --fetch downloads the page itself (works where the network
allows it). Snapshots go to evidence/ next to the journal with their SHA-256,
so a quote in the output can be checked against the page it came from.

Standard library only. Never edit the journal by hand: one changed character
breaks the chain and the validator rejects the whole run.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(HERE, "worklog_profile.json")
GENESIS = "0" * 64
MIN_FOUND_CHARS = 15
MIN_SNAPSHOT_TEXT = 300
MAX_PAGES_PER_MINUTE = 8
FUTURE_TOLERANCE_S = 120
TRACKING_PARAMS = ("utm_", "gclid", "fbclid", "ref", "spm", "scm", "_ga", "mc_", "srsltid")


# ---------------------------------------------------------------- time, urls
def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(value):
    if not value:
        return None
    v = str(value).strip().replace("Z", "+00:00")
    try:
        t = datetime.fromisoformat(v)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"):
            try:
                t = datetime.strptime(v, fmt)
                break
            except ValueError:
                t = None
        if t is None:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t


def minutes_between(a, b):
    if a is None or b is None:
        return None
    return (b - a).total_seconds() / 60.0


def norm_url(url):
    """Comparable form of a URL: lower-case host, no fragment, no tracking params, no trailing slash."""
    if not url:
        return ""
    u = urlparse(str(url).strip())
    host = u.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
         if not any(k.lower().startswith(p) for p in TRACKING_PARAMS)]
    path = u.path.rstrip("/") or "/"
    return urlunparse((u.scheme.lower() or "https", host, path, "", urlencode(sorted(q)), ""))


def domain_of(url):
    host = urlparse(str(url or "")).netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "net", "ac", "gov") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


# ---------------------------------------------------------------- profile
def load_profile(path=None):
    p = path or PROFILE_PATH
    if not os.path.exists(p):
        sys.exit("worklog_profile.json not found next to worklog.py")
    with open(p, encoding="utf-8") as fh:
        prof = json.load(fh)
    prof["_sha256"] = sha256_file(p)
    return prof


def phase_def(profile, pid):
    for ph in profile["phases"]:
        if ph["id"] == pid:
            return ph
    sys.exit("Unknown phase %s. Phases: %s" % (pid, ", ".join(p["id"] for p in profile["phases"])))


def phase_floor(ph, items):
    return float(ph.get("floor_min", 0)) + float(ph.get("floor_per_item_min", 0)) * items


def phase_min_pages(ph, items):
    return int(ph.get("min_pages", 0)) + int(ph.get("min_pages_per_item", 0)) * items


def run_floor(profile, items):
    phases = sum(phase_floor(ph, items) for ph in profile["phases"])
    return max(float(profile.get("run_floor_min", 0)), float(profile.get("run_floor_per_item_min", 0)) * items, phases)


# ---------------------------------------------------------------- journal io
def entry_hash(prev, entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    raw = prev + json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def read_journal(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({"_bad_line": n})
    return out


def append(path, kind, **fields):
    entries = read_journal(path)
    if entries and "_bad_line" in entries[-1]:
        sys.exit("Journal is damaged; it can't be continued.")
    prev = entries[-1]["hash"] if entries else GENESIS
    last_at = parse_time(entries[-1]["at"]) if entries else None
    at = now_iso()
    if last_at and parse_time(at) < last_at:
        sys.exit("System clock is behind the last journal entry; fix the clock, don't edit the journal.")
    entry = {"seq": len(entries), "at": at, "kind": kind}
    entry.update({k: v for k, v in fields.items() if v not in (None, "", [])})
    entry["prev"] = prev
    entry["hash"] = entry_hash(prev, entry)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return entry


# ---------------------------------------------------------------- snapshots
class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def text_of_file(path):
    with open(path, "rb") as fh:
        raw = fh.read().decode("utf-8", errors="replace")
    if re.search(r"<(html|body|div|p|span|meta)\b", raw[:5000], re.I):
        p = _Text()
        try:
            p.feed(raw)
            raw = " ".join(p.parts)
        except Exception:
            pass
    return norm_text(html.unescape(raw))


def norm_text(s):
    s = str(s or "").lower()
    s = s.replace("\u00a0", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-").replace("×", "x")
    return re.sub(r"\s+", " ", s).strip()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def store_snapshot(journal, src):
    evdir = os.path.join(os.path.dirname(os.path.abspath(journal)), "evidence")
    os.makedirs(evdir, exist_ok=True)
    digest = sha256_file(src)
    ext = os.path.splitext(src)[1].lower() or ".txt"
    name = digest[:16] + ext
    dst = os.path.join(evdir, name)
    if not os.path.exists(dst):
        shutil.copyfile(src, dst)
    text = text_of_file(dst)
    if len(text) < MIN_SNAPSHOT_TEXT:
        sys.exit("Snapshot has only %d characters of text: save the whole page, not a fragment." % len(text))
    return {"file": "evidence/" + name, "sha256": digest, "bytes": os.path.getsize(dst), "text_chars": len(text)}


def fetch_snapshot(journal, url):
    import tempfile
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (worklog snapshot)",
                                               "Accept-Language": "en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body, status = r.read(8_000_000), r.status
    except Exception as e:  # noqa: BLE001
        sys.exit("Could not fetch %s (%s). Open it in your browser, save the page and use --snapshot." % (url, e))
    fd, tmp = tempfile.mkstemp(suffix=".html")
    with os.fdopen(fd, "wb") as fh:
        fh.write(body)
    try:
        snap = store_snapshot(journal, tmp)
    finally:
        os.remove(tmp)
    snap["http_status"] = status
    return snap


def snapshot_texts(journal_path, entries):
    """{normalised url: [text, ...]} for every page entry with a snapshot that still matches its hash."""
    base = os.path.dirname(os.path.abspath(journal_path))
    out = {}
    for e in entries:
        snap = e.get("snapshot")
        if e.get("kind") != "page" or not snap:
            continue
        f = os.path.join(base, snap["file"])
        if os.path.exists(f) and sha256_file(f) == snap.get("sha256"):
            out.setdefault(norm_url(e.get("url")), []).append(text_of_file(f))
    return out


def quote_found(quote, texts):
    q = norm_text(quote)
    if len(q) < 3:
        return False
    for t in texts or []:
        if q in t:
            return True
        # tolerate punctuation/spacing differences in numbers and units ("25 W" vs "25W")
        qs, ts = re.sub(r"[\s,]", "", q), re.sub(r"[\s,]", "", t)
        if qs and qs in ts:
            return True
    return False


# ---------------------------------------------------------------- state
def state(entries):
    st = {"started": None, "finished": None, "items_declared": 0, "phases": {}, "items": {}, "open_phase": None,
          "open_item": None, "pages": [], "notes": []}
    for e in entries:
        k = e.get("kind")
        if k == "start":
            st["started"] = e
            st["items_declared"] = int(e.get("items") or 0)
        elif k == "phase-start":
            st["phases"][e["phase"]] = {"start": e, "end": None}
            st["open_phase"] = e["phase"]
        elif k == "phase-end":
            if e["phase"] in st["phases"]:
                st["phases"][e["phase"]]["end"] = e
            st["open_phase"] = None
        elif k == "item-start":
            st["items"].setdefault(e["item"], []).append({"start": e, "end": None, "phase": e.get("phase")})
            st["open_item"] = e["item"]
        elif k == "item-end":
            wins = st["items"].get(e["item"]) or []
            if wins and wins[-1]["end"] is None:
                wins[-1]["end"] = e
            st["open_item"] = None
        elif k == "page":
            st["pages"].append(e)
        elif k == "note":
            st["notes"].append(e)
        elif k == "finish":
            st["finished"] = e
    return st


def item_minutes(wins):
    total = 0.0
    for w in wins:
        if w["start"] and w["end"]:
            total += minutes_between(parse_time(w["start"]["at"]), parse_time(w["end"]["at"])) or 0
    return total


# ---------------------------------------------------------------- verify
def verify_chain(path, now=None):
    """Check that the journal is intact: valid JSON, consecutive seq, unbroken hash chain, time only moves forward.
    Return (errors, entries)."""
    entries = read_journal(path)
    if not entries:
        return ["JOURNAL: %s is missing or empty. Record the run with the skill's logging script." % path], []
    errs, prev, last = [], GENESIS, None
    now = now or datetime.now(timezone.utc)
    for i, e in enumerate(entries):
        if "_bad_line" in e:
            return errs + ["JOURNAL: line %d is not valid JSON (the journal was edited)" % e["_bad_line"]], []
        if e.get("seq") != i:
            errs.append("JOURNAL: entry %d has seq %s (lines removed or re-ordered)" % (i, e.get("seq")))
        if e.get("prev") != prev or entry_hash(prev, e) != e.get("hash"):
            return errs + ["JOURNAL: hash chain broken at entry %d (%s) - the journal was edited by hand"
                           % (i, e.get("kind"))], []
        t = parse_time(e.get("at"))
        if t is None:
            errs.append("JOURNAL: entry %d has no valid time" % i)
        else:
            if last and t < last:
                errs.append("JOURNAL: entry %d goes back in time" % i)
            if (t - now).total_seconds() > FUTURE_TOLERANCE_S:
                errs.append("JOURNAL: entry %d is in the future" % i)
            last = t
        prev = e["hash"]
    if entries[0].get("kind") != "start":
        errs.append("JOURNAL: the first entry must be 'start'")
    return errs, entries


def verify(path, profile=None, items=None, now=None):
    """Return (errors, info). errors is a list of strings; empty = journal is sound and complete."""
    profile = profile or load_profile()
    errs, entries = verify_chain(path, now)
    if not entries:
        return errs, {}
    if profile.get("skill") and entries[0].get("skill") not in (None, profile.get("skill")):
        errs.append("JOURNAL: journal belongs to skill %s, not %s" % (entries[0].get("skill"), profile.get("skill")))

    if profile.get("_sha256") and entries[0].get("profile_sha256") != profile.get("_sha256"):
        errs.append("JOURNAL: the run was recorded with a different worklog_profile.json than the skill's own; "
                    "floors must come from the skill's profile")

    st = state(entries)
    n_items = items if items is not None else st["items_declared"]
    n_items = max(n_items, int(profile.get("min_items", 0)))
    info = {"entries": len(entries), "pages": len(st["pages"]), "items": n_items, "state": st}

    # phases: all present, in order, closed, floors, pages, spread
    order = [p["id"] for p in profile["phases"]]
    seen_order = [e["phase"] for e in entries if e.get("kind") == "phase-start"]
    if profile.get("phase_order", True) and [p for p in seen_order if p in order] != [p for p in order if p in seen_order]:
        errs.append("PHASES: phases were not run in order (%s); expected %s" % (" > ".join(seen_order), " > ".join(order)))
    if len(seen_order) != len(set(seen_order)):
        errs.append("PHASES: a phase was started twice")
    for ph in profile["phases"]:
        rec = st["phases"].get(ph["id"])
        if not rec:
            errs.append("PHASES: %s (%s) never started" % (ph["id"], ph["name"]))
            continue
        if not rec["end"]:
            errs.append("PHASES: %s (%s) never closed" % (ph["id"], ph["name"]))
            continue
        a, b = parse_time(rec["start"]["at"]), parse_time(rec["end"]["at"])
        mins = minutes_between(a, b) or 0
        floor = phase_floor(ph, n_items)
        if mins + 0.01 < floor:
            errs.append("PHASES: %s ran %.1f min; floor is %.0f min" % (ph["id"], mins, floor))
        pages = [p for p in st["pages"] if p.get("phase") == ph["id"]]
        need = phase_min_pages(ph, n_items)
        if len(pages) < need:
            errs.append("PHASES: %s has %d pages logged; needs %d" % (ph["id"], len(pages), need))
        if pages and floor >= 4 and len(pages) >= 3:
            ts = sorted(parse_time(p["at"]) for p in pages)
            spread = minutes_between(ts[0], ts[-1]) or 0
            if spread < min(floor * 0.5, mins * 0.5):
                errs.append("PHASES: %s pages all logged within %.1f min of each other; spread the work over the phase"
                            % (ph["id"], spread))
        snaps = [p for p in pages if p.get("snapshot")]
        need_snaps = int(ph.get("min_snapshots", 0)) + int(ph.get("min_snapshots_per_item", 0)) * n_items
        if len(snaps) < need_snaps:
            errs.append("PHASES: %s has %d page snapshots; needs %d" % (ph["id"], len(snaps), need_snaps))
        need_dom = int(ph.get("min_domains", 0))
        if need_dom and len({domain_of(p.get("url")) for p in pages}) < need_dom:
            errs.append("PHASES: %s used pages from %d websites; needs %d different websites"
                        % (ph["id"], len({domain_of(p.get('url')) for p in pages}), need_dom))
        for req in ph.get("required_hosts", []):
            if not any(req in (urlparse(p.get("url", "")).netloc.lower()) for p in pages):
                errs.append("PHASES: %s must include a page on %s (live rules refresh)" % (ph["id"], req))

    # items: per-item windows in the item phase
    item_phase = profile.get("item_phase")
    item_floor = float(profile.get("item_floor_min", 0))
    if item_phase:
        done = {k: v for k, v in st["items"].items() if all(w["end"] for w in v)}
        if len(done) < n_items:
            errs.append("ITEMS: %d item work windows closed; the run declared %d" % (len(done), n_items))
        for k, wins in st["items"].items():
            if any(w["end"] is None for w in wins):
                errs.append("ITEMS: work window for %s never closed" % k)
            elif item_minutes(wins) + 0.01 < item_floor:
                errs.append("ITEMS: %s had %.1f min of work; floor is %.0f" % (k, item_minutes(wins), item_floor))
            pages = [p for p in st["pages"] if p.get("item") == k]
            need = int(profile.get("item_min_pages", 0))
            if len(pages) < need:
                errs.append("ITEMS: %s has %d pages logged; needs %d" % (k, len(pages), need))
            need_s = int(profile.get("item_min_snapshots", 0))
            if need_s and sum(1 for p in pages if p.get("snapshot")) < need_s:
                errs.append("ITEMS: %s has %d page snapshots; needs %d"
                            % (k, sum(1 for p in pages if p.get("snapshot")), need_s))

    # bursts: pages logged in bulk after the fact
    per_min = {}
    for p in st["pages"]:
        per_min[p["at"][:16]] = per_min.get(p["at"][:16], 0) + 1
    bursts = [m for m, c in per_min.items() if c > MAX_PAGES_PER_MINUTE]
    if bursts:
        errs.append("PACE: more than %d pages logged in one minute at %s; log each page when you read it"
                    % (MAX_PAGES_PER_MINUTE, ", ".join(sorted(bursts)[:5])))
    found = [norm_text(p.get("found")) for p in st["pages"]]
    dup = {f for f in found if f and found.count(f) > 3}
    if dup:
        errs.append("PACE: the same finding text is repeated on more than 3 pages (%s); write what each page showed"
                    % list(dup)[0][:60])

    # snapshots still match their hash
    base = os.path.dirname(os.path.abspath(path))
    for p in st["pages"]:
        s = p.get("snapshot")
        if s:
            f = os.path.join(base, s.get("file", ""))
            if not os.path.exists(f):
                errs.append("SNAPSHOT: %s is missing (page %s)" % (s.get("file"), p.get("url")))
            elif sha256_file(f) != s.get("sha256"):
                errs.append("SNAPSHOT: %s was changed after it was recorded" % s.get("file"))

    # run
    if not st["finished"]:
        errs.append("RUN: the journal was never finished (worklog.py finish)")
    else:
        mins = minutes_between(parse_time(st["started"]["at"]), parse_time(st["finished"]["at"])) or 0
        need = run_floor(profile, n_items)
        info["run_minutes"] = mins
        if mins + 0.01 < need:
            errs.append("RUN: %.0f min from start to finish; the floor for %d items is %.0f min" % (mins, n_items, need))
    return errs, info


def match_page(st, url, at=None, item=None, tolerance_min=3.0):
    """Find a journal page entry for url (and item) whose time is within tolerance of `at`."""
    nu = norm_url(url)
    t = parse_time(at) if at else None
    best = None
    for p in st["pages"]:
        if norm_url(p.get("url")) != nu:
            continue
        if item and p.get("item") and p.get("item") != item:
            continue
        if t is None:
            return p
        d = abs(minutes_between(parse_time(p["at"]), t) or 0)
        if d <= tolerance_min and (best is None or d < best[0]):
            best = (d, p)
    return best[1] if best else None


# ---------------------------------------------------------------- commands
def require_open(entries):
    st = state(entries)
    if not st["started"]:
        sys.exit("Run not started: worklog.py start JOURNAL ...")
    if st["finished"]:
        sys.exit("Run already finished at %s. A new run needs a new journal." % st["finished"]["at"])
    return st


def cmd_start(a, profile):
    if read_journal(a.journal):
        sys.exit("Journal already exists. Every run starts fresh: use a new journal file.")
    os.makedirs(os.path.dirname(os.path.abspath(a.journal)), exist_ok=True)
    items = max(int(a.items or 0), int(profile.get("min_items", 0)))
    e = append(a.journal, "start", skill=profile.get("skill"), target=a.target, items=items,
               profile_sha256=profile.get("_sha256"))
    print("Run started %s for %d items. Run floor: %.0f min. Phases: %s" % (
        e["at"], items, run_floor(profile, items),
        ", ".join("%s %s (%.0f min)" % (p["id"], p["name"], phase_floor(p, items)) for p in profile["phases"])))


def cmd_phase_start(a, profile):
    st = require_open(read_journal(a.journal))
    ph = phase_def(profile, a.phase)
    if st["open_phase"]:
        sys.exit("Close phase %s first: phases run one at a time." % st["open_phase"])
    if a.phase in st["phases"]:
        sys.exit("%s was already run." % a.phase)
    order = [p["id"] for p in profile["phases"]]
    if profile.get("phase_order", True):
        missing = [p for p in order[:order.index(a.phase)] if p not in st["phases"]]
        if missing:
            sys.exit("Run %s first (phases go in order)." % ", ".join(missing))
    n = st["items_declared"]
    e = append(a.journal, "phase-start", phase=a.phase)
    print("%s %s started %s. Floor %.0f min, at least %d pages logged.%s" % (
        a.phase, ph["name"], e["at"], phase_floor(ph, n), phase_min_pages(ph, n),
        (" " + ph["hint"]) if ph.get("hint") else ""))


def cmd_phase_end(a, profile):
    entries = read_journal(a.journal)
    st = require_open(entries)
    ph = phase_def(profile, a.phase)
    if st["open_phase"] != a.phase:
        sys.exit("%s is not the open phase." % a.phase)
    if st["open_item"]:
        sys.exit("Close the work window for %s first." % st["open_item"])
    n = st["items_declared"]
    mins = minutes_between(parse_time(st["phases"][a.phase]["start"]["at"]), parse_time(now_iso())) or 0
    floor = phase_floor(ph, n)
    if mins < floor:
        sys.exit("REFUSED: %s has run %.1f of its %.0f minute floor. Keep working: open more sources, re-check, "
                 "compare. Never wait the time out doing nothing." % (a.phase, mins, floor))
    pages = [p for p in st["pages"] if p.get("phase") == a.phase]
    need = phase_min_pages(ph, n)
    if len(pages) < need:
        sys.exit("REFUSED: %s has %d of %d required pages logged." % (a.phase, len(pages), need))
    need_s = int(ph.get("min_snapshots", 0)) + int(ph.get("min_snapshots_per_item", 0)) * n
    if sum(1 for p in pages if p.get("snapshot")) < need_s:
        sys.exit("REFUSED: %s has %d of %d required page snapshots." % (a.phase, sum(1 for p in pages if p.get("snapshot")), need_s))
    need_dom = int(ph.get("min_domains", 0))
    if need_dom and len({domain_of(p.get("url")) for p in pages}) < need_dom:
        sys.exit("REFUSED: %s used %d different websites; needs %d." % (a.phase, len({domain_of(p.get('url')) for p in pages}), need_dom))
    for req in ph.get("required_hosts", []):
        if not any(req in urlparse(p.get("url", "")).netloc.lower() for p in pages):
            sys.exit("REFUSED: %s needs at least one page on %s." % (a.phase, req))
    if profile.get("item_phase") == a.phase:
        done = [k for k, v in st["items"].items() if all(w["end"] for w in v)]
        if len(done) < n:
            sys.exit("REFUSED: %d of %d item work windows closed in %s." % (len(done), n, a.phase))
    append(a.journal, "phase-end", phase=a.phase)
    print("%s closed after %.1f min." % (a.phase, mins))


def cmd_item_start(a, profile):
    st = require_open(read_journal(a.journal))
    if profile.get("item_phase") and st["open_phase"] != profile["item_phase"]:
        sys.exit("Item work windows belong in phase %s." % profile["item_phase"])
    if st["open_item"]:
        sys.exit("Close the work window for %s first: one item at a time." % st["open_item"])
    append(a.journal, "item-start", item=a.item, phase=st["open_phase"])
    print("Work window for %s started. Floor %.0f min, at least %d pages." % (
        a.item, float(profile.get("item_floor_min", 0)), int(profile.get("item_min_pages", 0))))


def cmd_item_end(a, profile):
    st = require_open(read_journal(a.journal))
    if st["open_item"] != a.item:
        sys.exit("%s is not the open item." % a.item)
    wins = st["items"][a.item]
    open_min = minutes_between(parse_time(wins[-1]["start"]["at"]), parse_time(now_iso())) or 0
    total = item_minutes(wins) + open_min
    floor = float(profile.get("item_floor_min", 0))
    if total < floor:
        sys.exit("REFUSED: %s has %.1f of %.0f minutes of work. Go deeper: another supplier, more reviews, "
                 "another competitor, re-check the specs." % (a.item, total, floor))
    pages = [p for p in st["pages"] if p.get("item") == a.item]
    need = int(profile.get("item_min_pages", 0))
    if len(pages) < need:
        sys.exit("REFUSED: %s has %d of %d required pages logged." % (a.item, len(pages), need))
    need_s = int(profile.get("item_min_snapshots", 0))
    if sum(1 for p in pages if p.get("snapshot")) < need_s:
        sys.exit("REFUSED: %s has %d of %d required page snapshots." % (a.item, sum(1 for p in pages if p.get("snapshot")), need_s))
    append(a.journal, "item-end", item=a.item, phase=st["open_phase"])
    print("Work window for %s closed after %.1f min." % (a.item, total))


def cmd_page(a, profile):
    st = require_open(read_journal(a.journal))
    if not st["open_phase"]:
        sys.exit("Start a phase first: every page belongs to a phase.")
    u = urlparse(a.url or "")
    if u.scheme not in ("http", "https") or not u.netloc:
        sys.exit("--url must be the full http(s) address of the page you read.")
    if len((a.found or "").strip()) < MIN_FOUND_CHARS:
        sys.exit("--found must say what the page showed (at least %d characters)." % MIN_FOUND_CHARS)
    item = a.item or st["open_item"]
    if a.item and st["open_item"] and a.item != st["open_item"]:
        sys.exit("The open work window is %s, not %s." % (st["open_item"], a.item))
    snap = None
    if a.snapshot:
        if not os.path.exists(a.snapshot):
            sys.exit("Snapshot file not found: %s" % a.snapshot)
        snap = store_snapshot(a.journal, a.snapshot)
    elif a.fetch:
        snap = fetch_snapshot(a.journal, a.url)
    e = append(a.journal, "page", phase=st["open_phase"], item=item, url=a.url.strip(), tag=a.tag,
               found=a.found.strip(), snapshot=snap)
    print("page logged at %s%s  (use this as checked_at)" % (e["at"], " with snapshot " + snap["file"] if snap else ""))


def cmd_note(a, profile):
    st = require_open(read_journal(a.journal))
    append(a.journal, "note", phase=st["open_phase"], item=a.item or st["open_item"], text=a.text)
    print("note logged")


def cmd_finish(a, profile):
    entries = read_journal(a.journal)
    st = require_open(entries)
    if st["open_phase"]:
        sys.exit("Close phase %s first." % st["open_phase"])
    missing = [p["id"] for p in profile["phases"] if p["id"] not in st["phases"]]
    if missing:
        sys.exit("REFUSED: phases never run: %s" % ", ".join(missing))
    n = st["items_declared"]
    mins = minutes_between(parse_time(st["started"]["at"]), parse_time(now_iso())) or 0
    need = run_floor(profile, n)
    if mins < need:
        sys.exit("REFUSED: the run has taken %.0f of its %.0f minute floor." % (mins, need))
    e = append(a.journal, "finish", minutes=round(mins, 1), pages=len(st["pages"]))
    print("Run finished %s after %.0f min, %d pages logged. Use this time as run.finished_at." % (e["at"], mins, len(st["pages"])))


def cmd_status(a, profile):
    entries = read_journal(a.journal)
    st = state(entries)
    if not st["started"]:
        sys.exit("No run in this journal.")
    n = st["items_declared"]
    print("Started %s, %d items declared, %d pages logged, run floor %.0f min" % (
        st["started"]["at"], n, len(st["pages"]), run_floor(profile, n)))
    for ph in profile["phases"]:
        rec = st["phases"].get(ph["id"])
        pages = sum(1 for p in st["pages"] if p.get("phase") == ph["id"])
        if not rec:
            s = "not started"
        elif not rec["end"]:
            s = "open %.1f min" % (minutes_between(parse_time(rec["start"]["at"]), parse_time(now_iso())) or 0)
        else:
            s = "closed %.1f min" % (minutes_between(parse_time(rec["start"]["at"]), parse_time(rec["end"]["at"])) or 0)
        print("  %-4s %-40s %-18s pages %d/%d  floor %.0f" % (ph["id"], ph["name"][:40], s, pages,
                                                               phase_min_pages(ph, n), phase_floor(ph, n)))
    if profile.get("item_phase"):
        done = sum(1 for v in st["items"].values() if all(w["end"] for w in v))
        print("  items closed: %d/%d" % (done, n))


def cmd_verify(a, profile):
    errs, info = verify(a.journal, profile, items=a.items)
    for x in errs:
        print("FAIL " + x)
    print("%d entries, %d pages, %d items%s" % (info.get("entries", 0), info.get("pages", 0), info.get("items", 0),
                                                 ", %.0f min" % info["run_minutes"] if info.get("run_minutes") else ""))
    if errs:
        print("Result: FAIL")
        sys.exit(1)
    print("Result: PASS")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("journal"); s.add_argument("--target", required=True); s.add_argument("--items", type=int, default=0)
    for name in ("phase-start", "phase-end"):
        s = sub.add_parser(name); s.add_argument("journal"); s.add_argument("phase")
    for name in ("item-start", "item-end"):
        s = sub.add_parser(name); s.add_argument("journal"); s.add_argument("item")
    s = sub.add_parser("page"); s.add_argument("journal"); s.add_argument("--url", required=True); s.add_argument("--found", required=True)
    s.add_argument("--item"); s.add_argument("--tag"); s.add_argument("--snapshot"); s.add_argument("--fetch", action="store_true")
    s = sub.add_parser("note"); s.add_argument("journal"); s.add_argument("--text", required=True); s.add_argument("--item")
    for name in ("status", "finish"):
        s = sub.add_parser(name); s.add_argument("journal")
    s = sub.add_parser("verify"); s.add_argument("journal"); s.add_argument("--items", type=int)
    a = ap.parse_args()
    profile = load_profile(a.profile)
    {"start": cmd_start, "phase-start": cmd_phase_start, "phase-end": cmd_phase_end, "item-start": cmd_item_start,
     "item-end": cmd_item_end, "page": cmd_page, "note": cmd_note, "finish": cmd_finish, "status": cmd_status,
     "verify": cmd_verify}[a.cmd](a, profile)


if __name__ == "__main__":
    main()
