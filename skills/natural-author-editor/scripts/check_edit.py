#!/usr/bin/env python3
"""Compare a text before and after an edit and list the claims that moved.

    python3 check_edit.py original.md edited.md
    python3 check_edit.py --git HEAD README.md docs/guide.md
    cat edited.md | python3 check_edit.py original.md -
    python3 check_edit.py --pairs original.md edited.md

--pairs prints every sentence that carries a number, a hedge, a limit, a
negation, a condition or a duty next to what became of it, for a person or an
agent to read. That finds changes in meaning that no rule here can see.

Two kinds of finding:

  CHANGED  something that can be compared exactly: a number, a unit, a limit
           such as "up to", a date, a link, a quotation, code, a citation.
  CHECK    something a person should look at: a lost "may", a lost "not", a
           lost condition, "some" that became "all", a caveat that is gone.

Exit code: 0 nothing CHANGED, 1 something CHANGED (or any finding with
--strict), 2 the check could not run. Standard library only, no network.

The rules are English. The script compares wording; it does not understand the
text. A clean report means "none of these patterns fired", not "same meaning".
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

VERSION = "1.2.0"

CHANGED = "CHANGED"
CHECK = "CHECK"


@dataclass(frozen=True)
class Finding:
    level: str
    kind: str
    message: str
    before: str = ""
    after: str = ""


# --------------------------------------------------------------------------
# Reading the text
# --------------------------------------------------------------------------

_CHARS = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2011": "-",
})
_FENCE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n(.*?)^[ \t]*\1[ \t]*$", re.M | re.S)
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_URL = re.compile(r"https?://[^\s<>\"')\]]+|\bwww\.[^\s<>\"')\]]+")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]*\w")


class Text:
    """A text split into the parts that are compared separately."""

    def __init__(self, raw: str) -> None:
        text = raw.replace("\r\n", "\n").translate(_CHARS)
        self.raw_lower = _squash(text).lower()
        self.fences = [m.group(2).strip() for m in _FENCE.finditer(text)]
        text = _FENCE.sub("\n", text)
        self.code = {m.group(1).strip() for m in _INLINE_CODE.finditer(text)}
        text = _INLINE_CODE.sub(lambda m: " " + m.group(1) + " ", text)
        self.urls = {_trim_url(m.group(0)) for m in _URL.finditer(text)}
        text = re.sub(r"\]\([^)\s]*\)", "]", text)
        text = _URL.sub(" ", text)
        self.emails = {m.group(0).lower() for m in _EMAIL.finditer(text)}
        text = _EMAIL.sub(" ", text)
        text = re.sub(r"\*\*|__|(?<!\w)[*_](?=\S)|(?<=\S)[*_](?!\w)", "", text)
        text = re.sub(r"!?\[([^\]\n]*[^\]\d,; \n-][^\]\n]*)\]", r"\1", text)
        self.prose = text
        self.sentences = _sentences(text)
        self.lower = _squash(text).lower()


def _trim_url(url: str) -> str:
    return url.rstrip(".,;:!?*_").rstrip("/")


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


_ABBREV = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|vs|etc|e\.g|i\.e|al|Fig|No|Inc|Ltd|Jr|Sr|approx|a\.m|p\.m)\.$",
    re.I)


def _sentences(text: str) -> list[str]:
    out: list[str] = []
    # A blank line, a list item, a heading or a table row ends a sentence. So
    # does a short line with no full stop before a line that starts with a
    # capital, which is a title. Any other line break is only wrapping.
    text = re.sub(r"(?m)^(.{1,70}[^\s.!?,;:-])[ \t]*\n(?=[ \t]*[A-Z0-9\"])", r"\1\n\n", text)
    blocks = re.split(r"\n\s*\n|\n(?=\s*(?:[-*+•]|\d+[.)]|#{1,6}|\||>)\s)", text)
    for block in blocks:
        block = re.sub(r"^\s*(?:[-*+•>|]|\d+[.)]|#{1,6})\s+", "", block)
        block = _squash(block)
        start = 0
        for m in re.finditer(r"[.!?][\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])", block):
            piece = block[start:m.end()].strip()
            if _ABBREV.search(piece):
                continue
            out.append(piece)
            start = m.end()
        if block[start:].strip():
            out.append(block[start:].strip())
    return out


# --------------------------------------------------------------------------
# Numbers, units, limits, dates
# --------------------------------------------------------------------------

_SMALL = ("zero one two three four five six seven eight nine ten eleven twelve "
          "thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_WORD_VALUE = {w: i for i, w in enumerate(_SMALL)}
_WORD_VALUE.update({w: (i + 2) * 10 for i, w in enumerate(_TENS)})
_SCALE = {"hundred": 1e2, "thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6,
          "mn": 1e6, "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12,
          "lakh": 1e5, "lakhs": 1e5, "crore": 1e7, "crores": 1e7}
_UNIT = {
    "%": "%", "percent": "%", "per cent": "%", "percentage point": "pp",
    "ms": "ms", "millisecond": "ms", "second": "second", "sec": "second",
    "minute": "minute", "min": "minute", "hour": "hour", "hr": "hour",
    "day": "day", "week": "week", "month": "month", "year": "year",
    "decade": "decade", "mm": "mm", "cm": "cm", "km": "km", "mile": "mile",
    "mg": "mg", "kg": "kg", "kb": "kb", "mb": "mb", "gb": "gb", "tb": "tb",
    "°c": "°c", "°f": "°f", "km/h": "km/h", "mph": "mph",
    "foot": "foot", "feet": "foot", "ft": "foot", "inch": "inch",
    "inche": "inch", "pound": "pound", "lb": "pound", "ton": "ton",
    "litre": "litre", "liter": "litre", "gallon": "gallon", "acre": "acre",
}
_CURRENCY = "$€£¥₹"
_TENS_RE = "|".join(_TENS)
_WORDS_RE = "|".join(sorted(_WORD_VALUE, key=len, reverse=True))
_NUMBER = re.compile(
    rf"(?P<cur>[{_CURRENCY}]|\bRs\.?|\bUSD|\bEUR|\bINR)?\s?"
    rf"(?:(?P<num>(?<![\w.])\d{{1,3}}(?:,\d{{2,3}})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?|(?<=[{_CURRENCY}])\d[\d,]*(?:\.\d+)?)"
    rf"|(?P<word>\b(?:(?:{_TENS_RE})-(?:{_WORDS_RE})|{_WORDS_RE})\b))"
    r"(?P<scale>\s?(?:hundred|thousand|million|billion|trillion|lakhs?|crores?|bn|mn|[kKMB])\b)?"
    r"(?P<unit>[\s-]?(?:percentage points?|per cent|percent|%|°[CF]|km/h|mph|[A-Za-z]+)(?!\w))?",
    re.I)

_LIMITS = {
    "at least": "min", "no less than": "min", "no fewer than": "min",
    "a minimum of": "min", "minimum of": "min",
    "more than": "over", "over": "over", "above": "over", "upwards of": "over",
    "up to": "max", "at most": "max", "as many as": "max", "as much as": "max",
    "no more than": "max", "a maximum of": "max", "maximum of": "max",
    "less than": "under", "fewer than": "under", "under": "under", "below": "under",
    "about": "about", "around": "about", "roughly": "about",
    "approximately": "about", "approx.": "about", "approx": "about",
    "some": "about", "maybe": "about", "perhaps": "about", "an estimated": "about", "estimated": "about", "~": "about",
    "nearly": "almost", "almost": "almost", "close to": "almost", "just under": "almost",
}
# Different words, same direction. "Nearly 40" and "just under 40" are the same
# claim, and so are "nearly 40" and "about 40" for the purpose of an edit.
_LIMIT_GROUP = {"min": {"min", "over"}, "over": {"over", "min"},
                "max": {"max"}, "under": {"under", "almost", "max"},
                "about": {"about", "almost"}, "almost": {"almost", "about", "under"}}
_LIMIT_RE = re.compile(
    r"(?:^|(?<=[\s(]))(" + "|".join(re.escape(k) for k in sorted(_LIMITS, key=len, reverse=True))
    + r")[\s-]*(?:the\s+)?$", re.I)
_LIMIT_AFTER = re.compile(
    r"^\s*(?:(?:\w+\s+){0,3}(or more|or less|or fewer|and up|\+|at least|at most|"
    r"or higher|or above|or lower|or below|or so|ish\b))", re.I)
_AFTER_KIND = {"or more": "min", "and up": "min", "+": "min", "at least": "min",
               "or higher": "min", "or above": "min", "or less": "max",
               "or so": "about", "ish": "about", "or fewer": "max", "at most": "max", "or lower": "max", "or below": "max"}


@dataclass(frozen=True)
class Number:
    value: float
    unit: str
    limit: str
    digits: bool
    shown: str
    context: frozenset
    lead: str


_MONTHS = "january february march april may june july august september october november december".split()
_MON = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_DATE_FORMS = [
    re.compile(r"\b(?P<y>\d{4})-(?P<n>\d{2})-(?P<d>\d{2})\b"),
    re.compile(rf"\b(?P<m>{_MON})\.?\s+(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?!\d)(?:,?\s+(?P<y>\d{{4}}))?\b"),
    re.compile(rf"\b(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m>{_MON})\b\.?(?:,?\s+(?P<y>\d{{4}}))?"),
    re.compile(rf"\b(?P<m>{_MON})\.?,?\s+(?P<y>\d{{4}})\b"),
]
_TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b\.?|\b([01]?\d|2[0-3]):([0-5]\d)\b", re.I)
_WEEKDAY = re.compile(r"\b(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)days?\b")


def _dates(text: str) -> tuple[dict, str]:
    """Return {(year, month, day): shown} and the text with dates blanked."""
    found: dict = {}
    for form in _DATE_FORMS:
        def take(m: re.Match) -> str:
            g = m.groupdict()
            if g.get("n"):
                month = int(g["n"])
            else:
                month = next(i for i, name in enumerate(_MONTHS, 1)
                             if name.startswith(g["m"].lower()[:3]))
            key = (int(g["y"]) if g.get("y") else None, month,
                   int(g["d"]) if g.get("d") else None)
            found.setdefault(key, m.group(0).strip())
            return " " * len(m.group(0))
        text = form.sub(take, text)
    return found, text


def _times(text: str) -> tuple[dict, str]:
    found: dict = {}

    def take(m: re.Match) -> str:
        if m.group(3):
            hour = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
            minute = int(m.group(2) or 0)
        else:
            hour, minute = int(m.group(4)), int(m.group(5))
        found.setdefault((hour, minute), m.group(0).strip())
        return " " * len(m.group(0))
    return found, _TIME.sub(take, text)


def _same_date(a: tuple, b: tuple) -> bool:
    """Equal, or one of them only leaves something out."""
    return all(x is None or y is None or x == y for x, y in zip(a, b)) and (
        a[1] == b[1])


def _unit(raw: str) -> str:
    word = raw.strip(" -").lower()
    for form in (word, word[:-1] if word.endswith("s") else word):
        if form in _UNIT:
            return _UNIT[form]
    return ""


def _numbers(sentences: list[str]) -> list[Number]:
    out = []
    for sentence in sentences:
        # Citation markers and list numbers are handled elsewhere.
        sentence = re.sub(r"\[\d+(?:\s*[,–-]\s*\d+)*\]", " ", sentence)
        for m in _NUMBER.finditer(sentence):
            if m.group("num"):
                value = float(m.group("num").replace(",", ""))
            else:
                word = m.group("word").lower()
                if word in ("one", "zero") and not (m.group("scale") or m.group("cur")):
                    continue
                value = float(sum(_WORD_VALUE[p] for p in word.split("-")))
            scale = (m.group("scale") or "").strip().lower()
            end = m.end()
            if scale:
                value *= _SCALE[scale]
            unit = _unit(m.group("unit") or "")
            if not unit:
                end = m.end("scale") if m.group("scale") else max(m.end("num"), m.end("word"))
            if m.group("cur"):
                unit = {"rs": "₹", "rs.": "₹", "inr": "₹", "usd": "$", "eur": "€"}.get(
                    m.group("cur").lower(), m.group("cur"))
            before, after = sentence[max(0, m.start() - 160):m.start()], sentence[end:end + 160]
            hit = _LIMIT_RE.search(before)
            limit = _LIMITS[hit.group(1).lower()] if hit else ""
            tail = _LIMIT_AFTER.match(after)
            shown = sentence[m.start():end].strip()
            if hit:
                shown = hit.group(1) + " " + shown
            elif tail:
                limit = _AFTER_KIND[tail.group(1).lower()]
                shown += tail.group(0)
            context = _context(before, after)
            out.append(Number(round(value, 6), unit, limit, bool(m.group("num")), shown, context,
                              (re.findall(r"(\w+)\s*$", before.lower()) or [""])[0]))
    return out


def _context(before: str, after: str) -> frozenset:
    """The words a number belongs to: its own clause, up to the next number."""
    cut = r"[,;:.()]\s|\band\b|\bwhile\b|\d+"
    near = re.split(cut, before)[-1], re.split(cut, after)[0]
    labels = re.findall(r"(?<=\s)[A-Z]\b", near[0] + near[1])  # group A, plan B
    return frozenset(_stems(near[0])[-5:] + _stems(near[1])[:5] + labels)


def _compare_numbers(a: Text, b: Text) -> list[Finding]:
    out: list[Finding] = []
    da, ta = _dates("\n".join(a.sentences))
    db, tb = _dates("\n".join(b.sentences))
    for key, shown in da.items():
        if not any(_same_date(key, other) for other in db):
            out.append(Finding(CHANGED, "date", f"date is gone: {shown}", shown))
    for key, shown in db.items():
        if not any(_same_date(key, other) for other in da):
            out.append(Finding(CHANGED, "date", f"date is new: {shown}", "", shown))
    ha, ta = _times(ta)
    hb, tb = _times(tb)
    na, nb = _numbers(ta.split("\n")), _numbers(tb.split("\n"))
    # "3 to 5 PM" gives the 3 no marker of its own, so let the hour match.
    hours_a = {h % 12 or 12 for h, _ in ha} | {h for h, _ in ha}
    hours_b = {h % 12 or 12 for h, _ in hb} | {h for h, _ in hb}
    values_a, values_b = {n.value for n in na}, {n.value for n in nb}
    for key, shown in ha.items():
        if key not in hb and not (not key[1] and (key[0] % 12 or 12) in values_b):
            out.append(Finding(CHANGED, "time", f"time is gone: {shown}", shown))
    for key, shown in hb.items():
        if key not in ha and not (not key[1] and (key[0] % 12 or 12) in values_a):
            out.append(Finding(CHANGED, "time", f"time is new: {shown}", "", shown))

    seen: set = set()
    for n in na:
        same = [m for m in nb if m.value == n.value]
        if not same:
            if n.value in hours_b or (n.value, "gone") in seen:
                continue
            seen.add((n.value, "gone"))
            # A small number written as a word is often just "two ways to".
            level = CHANGED if n.digits else CHECK
            out.append(Finding(level, "number", f"number is gone: {n.shown}", n.shown))
            continue
        if n.unit and all(m.unit and m.unit != n.unit for m in same):
            out.append(Finding(CHANGED, "unit", f"unit changed: {n.shown} -> {same[0].shown}",
                               n.shown, same[0].shown))
            continue
        kinds = {m.limit for m in same}
        plain_too = any(not m.limit for m in na if m.value == n.value)
        if n.limit and not plain_too and not (_LIMIT_GROUP[n.limit] & kinds):
            out.append(Finding(CHANGED, "limit", f"limit changed: {n.shown} -> {same[0].shown}",
                               n.shown, same[0].shown))
        elif not n.limit and kinds and "" not in kinds and not any(
                m.limit for m in na if m.value == n.value):
            out.append(Finding(CHANGED, "limit", f"limit added: {n.shown} -> {same[0].shown}",
                               n.shown, same[0].shown))
    for m in nb:
        if m.value not in values_a and m.value not in hours_a and (m.value, "new") not in seen:
            seen.add((m.value, "new"))
            level = CHANGED if m.digits else CHECK
            out.append(Finding(level, "number", f"number is new: {m.shown}", "", m.shown))
    out += _swapped(na, nb)
    return out


def _ranges(numbers: list[Number]) -> list[tuple[float, float, str]]:
    """Pairs written as "from X to Y"."""
    return [(x.value, y.value, f"from {x.shown} to {y.shown}")
            for x, y in zip(numbers, numbers[1:]) if x.lead == "from" and y.lead == "to"]


def _swapped(na: list[Number], nb: list[Number]) -> list[Finding]:
    """Two numbers that traded places, each now sitting in the other's words."""
    out = []
    turned = {(y, x): shown for x, y, shown in _ranges(na)}
    for x, y, _ in _ranges(nb):
        if x != y and (x, y) in turned and (y, x) not in turned:
            out.append(Finding(CHANGED, "swap", f"direction reversed: {turned[(x, y)]}", turned[(x, y)]))
            return out
    once_a = {n.value: n for n in na if sum(m.value == n.value for m in na) == 1}
    once_b = {n.value: n for n in nb if sum(m.value == n.value for m in nb) == 1}
    values = [v for v in once_a if v in once_b]
    for i, x in enumerate(values):
        for y in values[i + 1:i + 40]:  # far apart is not a swap
            ax, ay, bx, by = once_a[x], once_a[y], once_b[x], once_b[y]
            shared = ax.context & ay.context
            own_x, own_y = ax.context - shared, ay.context - shared
            if (len(own_x & by.context) > len(own_x & bx.context)
                    and len(own_y & bx.context) > len(own_y & by.context)):
                out.append(Finding(CHANGED, "swap", f"numbers traded places: {ax.shown} and {ay.shown}",
                                   ax.shown, ay.shown))
    return out


# --------------------------------------------------------------------------
# Links, quotations, code, citations, names
# --------------------------------------------------------------------------

_QUOTE = re.compile(r'(?<!\w)"([^"\n]{2,600}?)"(?!\w)')
_CITE_NUM = re.compile(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]")
_CITE_NAME = re.compile(r"\(([A-Z][\w'-]+(?:\s+(?:et al\.|(?:and|&)\s+[A-Z][\w'-]+))?),?\s+(\d{4}[a-z]?)\)")


def _quote_key(q: str) -> str:
    return re.sub(r"[^\w%$€£]+", " ", q.lower()).strip()


def _compare_exact(a: Text, b: Text) -> list[Finding]:
    out: list[Finding] = []

    def sets(kind: str, x: set, y: set) -> None:
        for item in sorted(x - y):
            out.append(Finding(CHANGED, kind, f"{kind} is gone: {item}", item))
        for item in sorted(y - x):
            out.append(Finding(CHANGED, kind, f"{kind} is new: {item}", "", item))

    sets("link", a.urls, b.urls)
    sets("email address", a.emails, b.emails)
    sets("citation", {m.group(1) for m in _CITE_NUM.finditer(a.prose)},
         {m.group(1) for m in _CITE_NUM.finditer(b.prose)})
    sets("citation", {f"{m.group(1)}, {m.group(2)}" for m in _CITE_NAME.finditer(a.prose)},
         {f"{m.group(1)}, {m.group(2)}" for m in _CITE_NAME.finditer(b.prose)})
    gone_code = {c for c in a.code if not re.search(
        rf"(?<![\w-]){re.escape(_squash(c))}(?![\w-])", b.raw_lower, re.I)}
    for item in sorted(gone_code):
        out.append(Finding(CHANGED, "code", f"code is gone: {item}", item))
    if Counter(a.fences) != Counter(b.fences):
        out.append(Finding(CHANGED, "code", "a fenced code block changed"))

    ka, kb = _quote_key(a.prose), _quote_key(b.prose)
    quotes_b = [_quote_key(m.group(1)) for m in _QUOTE.finditer(b.prose)]
    for m in _QUOTE.finditer(a.prose):
        key = _quote_key(m.group(1))
        if len(key.split()) >= 3 and key not in kb:
            out.append(Finding(CHANGED, "quotation", f'quotation changed or gone: "{m.group(1)}"', m.group(1)))
        elif len(key.split()) >= 3 and not any(key in q or q in key for q in quotes_b):
            out.append(Finding(CHECK, "quotation", f'quotation lost its marks: "{m.group(1)}"', m.group(1)))
    for m in _QUOTE.finditer(b.prose):
        key = _quote_key(m.group(1))
        if len(key.split()) >= 3 and key not in ka:
            out.append(Finding(CHANGED, "quotation", f'quotation is new: "{m.group(1)}"', "", m.group(1)))
    return out


_NAME = re.compile(r"\b[A-Z][\w'-]*(?:[A-Z]|\w)\b")
_NOT_NAMES = set("""i i'm i've i'll i'd ok am pm the a an and or but if in on at to for of by with from as is are
was were be this that these those it its we our you your they their he she his her my me us hi hello hey dear thanks
thank regards best cheers sincerely subject re fwd ps faq tl dr note yes no not new now here there what when where who
why how all any some each every one two three four five six seven eight nine ten first second third next last today
tomorrow yesterday monday tuesday wednesday thursday friday saturday sunday january february march april may june july
august september october november december q1 q2 q3 q4 let let's also so then than because while after before during
please just""".split())


def _names(t: Text) -> dict[str, str]:
    found: dict[str, str] = {}
    for s in t.sentences:
        words = re.findall(r"[A-Za-z][\w'-]*", s)
        caps = sum(w[0].isupper() for w in words)
        if len(words) >= 3 and sum(w.isupper() for w in words) / len(words) > 0.5:
            continue  # shouting
        if len(words) >= 2 and caps / len(words) > 0.6 and not s.rstrip().endswith((".", "!", "?")):
            continue  # a title or a label
        for m in _NAME.finditer(s):
            word = re.sub(r"'s$", "", m.group(0))
            if word.lower() in _NOT_NAMES:
                continue
            prev = s[:m.start()].rstrip()
            starts = not prev or prev[-1] in ".!?:\"'(-—–|#•"
            if starts and not re.search(r"[A-Z\d]", word[1:]):
                continue
            found.setdefault(word.lower(), word)
    return found


def _compare_names(a: Text, b: Text) -> list[Finding]:
    out = []

    def has(text: Text, word: str) -> bool:
        parts = [p for p in word.split("-") if p]
        return all(re.search(rf"\b{re.escape(p)}", text.lower) for p in parts)

    for key, shown in _names(a).items():
        if not has(b, key):
            out.append(Finding(CHECK, "name", f"name is gone: {shown}", shown))
    for key, shown in _names(b).items():
        if not has(a, key):
            out.append(Finding(CHECK, "name", f"name is new: {shown}", "", shown))
    return out


# --------------------------------------------------------------------------
# How strongly something is claimed
# --------------------------------------------------------------------------

_STOP = set("""a an the and or but so of to in on at for by with from as is are was were be been being am it its this
that these those i we you they he she me us them our your their his her my there here then than do does did done has
have had having will would can could may might must shall should not no just very really also too only even still
if when while because about into over under up out off more most less least some any all each every who which what how
where why get got make makes made let lets""".split())


def _stem(word: str) -> str:
    w = word.lower().replace("'s", "").replace("'", "")
    for suffix in ("ations", "ation", "ments", "ment", "ingly", "edly", "ings", "ing",
                   "ies", "ied", "ers", "er", "ed", "es", "ly", "s", "e", "y"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            break
    if len(w) > 3 and w[-1] == w[-2]:
        w = w[:-1]
    return w


def _stems(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'-]*|\d[\d,.]*\d|\d", text)
            if w.lower() not in _STOP]


def _rx(*words: str) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)


_VERB_AFTER = r"(?:\s+\w+ly)?\s+(?!be\b)[a-z]{3,}"

# "May" with a capital is the month, unless it opens a question or a wish.
_MAY = r"(?-i:may)(?! \d)|^(?-i:May)(?= (?:I|we|you|they|it|the)\b)"
HEDGE = _rx(
    _MAY, "might", "could", "perhaps", "maybe", "possibly", "potentially", "probably",
    "likely", "unlikely", "appears? (?:to|that)", "apparently", "seems?", "seemed", "suggests?", "suggested",
    "indicates?", r"(?:i|we) (?:think|believe|guess|suspect|expect)", "in my (?:view|opinion|experience)",
    "tends? to", "should help", "expected to", "estimates?", "estimated", "projected",
    "aims? to", "intend(?:s|ed)? to", "plans? to", "planning to", "planned", "hopes? to", "hoping to",
    "early (?:results|data|signs|tests)", "preliminary", "so far", "as far as (?:i|we) know",
    "not sure", "unclear", "reportedly", "allegedly", "not necessarily", "arguably", "a chance", "chances are")
ADDED_HEDGE = _rx(_MAY, "might", "possibly", "perhaps", "probably", "potentially", "seems?", "appears? to")
# The softer words count when an edit replaces one hedge by another, but losing
# one of them on its own is too common in faithful edits to report.
HEDGE_SOFT = _rx("can", "helps?", "should", "roughly", "about", "some", "often",
                 "usually", "generally", "typically", "looks? like", "looks?", "feels?", "hope", "if",
                 "guess", "think", "believe", "suspect", "expect", "aim(?:ing)?", "goal", "trying", "try",
                 "plan", "want", "chance", "or so")
PARTIAL = re.compile(
    rf"\b(?:(?:helps|helped) with\b|(?:helps?|helped|helping)(?: (?!us\b|me\b)(?:you|them|your|our|their|\w+s))?(?: to)?(?! (?:us|me|with|you|them|from|and|or|out)\b){_VERB_AFTER}"
    r"|contribut\w+ to|(?:is|are|was|were) (?:associated|linked|correlated) (?:with|to)"
    r"|associated with|linked to|correlated? with|plays? a (?:part|role)|partly|in part|one of the reasons)\b", re.I)
_MODAL_HELP = _rx("(?:can|could|may|might) help")
PARTIAL_OK = _rx("helps?", "helped", "helping", "contribut\\w+", "associat\\w+", "link(?:ed|s)?",
                 "correlat\\w+", "part", "role", "partly", "support(?:s|ed)?",
                 "one (?:reason|of)", "so (?:you|we|they|it|that)", "makes? it easier", "easier", "lets?", "allows?",
                 "gives?", "aims?", "designed to", "assist\\w*")
NEGATION = re.compile(
    r"\b(?:not(?! (?:only|just|merely|simply|about|because)\b)|never|cannot|can't|won't|don't|doesn't|didn't|isn't|aren't"
    r"|wasn't|weren't|hasn't|haven't|hadn't|shouldn't|wouldn't|couldn't|without|none|nobody|nothing|neither|nor"
    r"|no(?= (?:longer|evidence|change|effect|difference|guarantee|data|results?|plans?|one|cost|charge|fee|refunds?|liability|side|risk|new|additional|further|extra|other)\b))\b",
    re.I)
NEGATION_OK = re.compile(
    NEGATION.pattern + r"|\b(?:no|un\w+|in(?:complete|valid|correct|sufficient|eligible)|non-?\w+|fails?|failed|lacks?|lacking|"
    r"missing|avoids?|stop(?:s|ped)?|exclud\w+|except|free|only|instead|rather|rarely|hardly|few|little|less|zero|"
    r"refus\w+|declin\w+|prevent\w*|skip\w*|absent|less|before|yet|still|remain\w*|keep|kept|stay\w*|nor|ain't|disabled?|"
    r"off|out of|fix\w*|against|wrong|bad|hard|impossible|difficult)\b", re.I)
CONDITION = _rx("unless", "except(?: for| that| when| in)?", "only (?:if|when|for|after|in|on|with|applies)",
                "provided (?:that|you|the)", "as long as", "subject to", "depending on", "depends on",
                "in some cases", "in certain cases", "where (?:applicable|available|possible)",
                "while (?:supplies|stocks) last", r"(?<!as )(?<!see )if (?!you(?:'d| would) like|you have any|you need any|there's anything|that sounds|not)")
CONDITION_OK = _rx("unless", "except\\w*", "only", "provided", "as long as", "subject to", "depend\\w*",
                   "otherwise", "if", "when", "whenever", "once", "until", "whether", "in the event", "in some cases", "certain", "where", "while",
                   "without", "with", "but", "though", "apart from", "other than", "either", "in case", "should you", "or",
                   "for (?:any|anyone|those|people|customers|users|teams)", "anyone", "whoever", "any", "before", "after")
# How much or how often, from less to more.
_LADDER = [
    _rx("few", "a few", "rarely", "seldom", "occasionally", "some", "sometimes", "several", "certain",
        "partially", "in some cases"),
    _rx("many", "often", "frequently", "commonly", "a number of", "half"),
    _rx("(?<!the )(?<!at )most", "mostly", "mainly", "largely", "usually", "typically", "generally", "normally",
        "in most cases", "a majority", "nearly all", "almost all", "almost every", "almost always"),
    _rx("all", "every", "everyone", "everybody", "everything", "always", "entire", "entirely", "any",
        "completely", "fully", "never", "nobody", "none", "invariably", "100%", "the rest of"),
]


def _rung(text: str) -> tuple[int, str]:
    """The highest rung of the ladder that the text uses, or -1."""
    for i in range(len(_LADDER) - 1, -1, -1):
        hit = _LADDER[i].search(text)
        if hit:
            return i, hit.group(0)
    return -1, ""


DUTY = _rx("must", "required", "requires?", "mandatory", "have to", "has to", "need to", "needs to", "shall",
           "obligat\\w+", "cannot", "can't", "may not", "must not")
ADVICE = _rx("should", "recommend\\w*", "advis\\w+", "suggest\\w*", "consider", "ideally", "optional\\w*", "encourag\\w+",
             "ought to")
SURE = _rx("guarantee[sd]?", "guaranteed", "proven", "proves?", "proved", "definitely", "undoubtedly", "certainly",
           "without (?:a )?doubt", "clearly", "always", "never", "ensures", "eliminates?", "impossible",
           "the only", "the best", "completely", "in every case", "no question")

_CHAFF = re.compile(
    r"^(?:hi|hello|hey|dear|thanks|thank you|best|regards|cheers)\b.{0,40}$"
    r"|\b(?:let (?:me|us) know|feel free|happy to|reach out|don't hesitate|not hesitate|get in touch|questions\?)\b", re.I)


class _Aligner:
    """Find where each original sentence went, by shared content words."""

    def __init__(self, a: list[str], b: list[str]) -> None:
        self.a, self.b = a, b
        self.sa = [set(_stems(s)) for s in a]
        self.sb = [set(_stems(s)) for s in b]
        df = Counter(w for s in self.sa + self.sb for w in s)
        self.weight = {w: 1.0 / (1 + n / 4) for w, n in df.items()}
        self.total_a = [self._w(x) for x in self.sa]
        self.total_b = [self._w(y) for y in self.sb]
        self.where_a, self.where_b = self._index(self.sa), self._index(self.sb)
        self.exact = {s: j for j, s in enumerate(b)}

    @staticmethod
    def _index(sentences: list[set]) -> dict[str, list[int]]:
        where: dict[str, list[int]] = {}
        for i, words in enumerate(sentences):
            for w in words:
                where.setdefault(w, []).append(i)
        return where

    def _w(self, words: set) -> float:
        return sum(self.weight[w] for w in words)

    def _ranked(self, x: set, total: float, sentences: list[set], totals: list[float],
                where: dict[str, list[int]]) -> list[tuple[float, int]]:
        shared_weight: dict[int, float] = {}
        shared_count: Counter = Counter()
        for w in x:
            for j in where.get(w, ()):
                shared_weight[j] = shared_weight.get(j, 0.0) + self.weight[w]
                shared_count[j] += 1
        return [(got / max(min(total, totals[j]), 0.8), j) for j, got in shared_weight.items()
                if shared_count[j] > 1 or min(len(x), len(sentences[j])) <= 2]

    def there(self, i: int) -> list[int]:
        """Indexes in the edited text that carry original sentence i."""
        if self.a[i] in self.exact:
            return [self.exact[self.a[i]]]
        x = self.sa[i]
        scores = self._ranked(x, self.total_a[i], self.sb, self.total_b, self.where_b)
        best = max(scores, default=(0.0, -1))
        if best[0] < 0.34:
            return []
        keep = {j for s, j in scores if s >= 0.6 * best[0] and s >= 0.3}
        # One sentence is often split in two, so look at the neighbours too.
        for j in (best[1] - 1, best[1] + 1):
            if 0 <= j < len(self.sb) and x & self.sb[j]:
                keep.add(j)
        return sorted(keep)

    def back(self, j: int) -> list[int]:
        """Indexes in the original text that edited sentence j came from."""
        scores = self._ranked(self.sb[j], self.total_b[j], self.sa, self.total_a, self.where_a)
        best = max(scores, default=(0.0, -1))
        return sorted(i for s, i in scores if best[0] >= 0.34 and s >= 0.6 * best[0])


_LOSSES = [
    # kind, what must be lost, what counts as still there, message
    ("certainty", HEDGE, HEDGE, "a hedge is gone, so the claim is stronger"),
    ("credit", PARTIAL, PARTIAL_OK, '"helps" or "linked to" became a plain claim'),
    ("negation", NEGATION, NEGATION_OK, "a negation is gone"),
    ("condition", CONDITION, CONDITION_OK, "a condition is gone"),
]


def _softened_elsewhere(kind: str, before: str, after: str) -> bool:
    """A softer word that the edit put in to replace the one it took out.

    A "can" that was in the original all along replaces nothing.
    """
    old = {m.group(0).lower() for m in HEDGE_SOFT.finditer(before)}
    new = {m.group(0).lower() for m in HEDGE_SOFT.finditer(after)}
    if kind == "certainty":
        return bool(new - old)
    if kind == "credit":
        return bool(HEDGE.search(after) or "can" in new) and not _MODAL_HELP.search(before)
    return False


def _nearest(hit: re.Match, before: str, spots: list[str]) -> str:
    """The edited sentences that carry the words next to the hit.

    A paragraph can hold several hedges, and one of them must not vouch for
    another. When no edited sentence shares those words, look at all of them.
    """
    head = set(_stems(before[hit.start():])[:6]) | set(_stems(before[:hit.start()])[-3:])
    counts = [len(head & set(_stems(s))) for s in spots]
    best = max(counts, default=0)
    if best < 2:
        return " ".join(spots)
    return " ".join(s for s, n in zip(spots, counts) if n >= max(2, 0.7 * best))


def _compare_claims(a: Text, b: Text) -> list[Finding]:
    out: list[Finding] = []
    al = _Aligner(a.sentences, b.sentences)
    words_b = {w for y in al.sb for w in y}
    for i, s in enumerate(a.sentences):
        if s in al.exact or _CHAFF.search(s) or len(al.sa[i]) < 2:
            continue
        spots = al.there(i)
        target = " ".join(b.sentences[j] for j in spots)
        if not spots:
            hit = CONDITION.search(s) or NEGATION.search(s) or HEDGE.search(s)
            if hit and not al.sa[i] <= words_b:
                out.append(Finding(CHECK, "caveat", f'a sentence with "{hit.group(0)}" has no counterpart', s))
            continue
        for kind, lost, still, message in _LOSSES:
            hit = lost.search(s)
            if not hit:
                continue
            near = _nearest(hit, s, [b.sentences[j] for j in spots])
            if not still.search(near) and not _softened_elsewhere(kind, s, near):
                out.append(Finding(CHECK, kind, f'{message} ("{hit.group(0).strip()}")', s, near))
        (low, some), (high, every) = _rung(s), _rung(target)
        if 0 <= low < high and not _LADDER[low].search(target):
            out.append(Finding(CHECK, "scope", f'"{some}" became "{every}"', s, target))
        duty, advice = DUTY.search(s), ADVICE.search(s)
        if duty and not advice and ADVICE.search(target) and not DUTY.search(target):
            out.append(Finding(CHECK, "duty", f'"{duty.group(0)}" became "{ADVICE.search(target).group(0)}"', s, target))
        if advice and not duty and DUTY.search(target) and not ADVICE.search(target):
            out.append(Finding(CHECK, "duty", f'"{advice.group(0)}" became "{DUTY.search(target).group(0)}"', s, target))
    kept = set(a.sentences)
    for j, s in enumerate(b.sentences):
        if s in kept or not (SURE.search(s) or ADDED_HEDGE.search(s)):
            continue
        came_from = al.back(j)
        source = " ".join(a.sentences[i] for i in came_from) or a.prose
        soft = ADDED_HEDGE.search(s)
        if soft and came_from and not HEDGE.search(source) and not HEDGE_SOFT.search(source):
            out.append(Finding(CHECK, "certainty", f'the edit adds "{soft.group(0)}", so the claim is weaker', source, s))
        hit = SURE.search(s)
        if not hit:
            continue
        if hit.group(0).lower() == "never" and NEGATION.search(source):
            continue
        if not SURE.search(source) and _rung(source)[0] < 3:
            out.append(Finding(CHECK, "certainty", f'the edit adds "{hit.group(0)}"',
                               source if came_from else "", s))
    return out


def pairs(original: str, edited: str) -> list[tuple[str, str]]:
    """Each original sentence that makes a checkable claim, and where it went.

    Sentences that came through word for word are left out. An empty second
    part means that no edited sentence matches.
    """
    a, b = Text(original), Text(edited)
    al = _Aligner(a.sentences, b.sentences)
    same = {_quote_key(s) for s in b.sentences}
    marks = (HEDGE, PARTIAL, NEGATION, CONDITION, DUTY, ADVICE, SURE, *_LADDER)
    out = []
    for i, s in enumerate(a.sentences):
        claim = any(rx.search(s) for rx in marks) or _numbers([s]) or re.search(r"\d", s)
        if claim and _quote_key(s) not in same:
            out.append((s, " ".join(b.sentences[j] for j in al.there(i))))
    return out


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def compare(original: str, edited: str, allow: tuple[str, ...] = ()) -> list[Finding]:
    """All findings, exact ones first. This is the function to import."""
    a, b = Text(original), Text(edited)
    if a.raw_lower == b.raw_lower:
        return []
    found = _compare_numbers(a, b) + _compare_exact(a, b) + _compare_names(a, b) + _compare_claims(a, b)
    found = [f for f in found
             if not any(x and x.lower() in (f.before + " " + f.after + " " + f.message).lower() for x in allow)]
    return sorted(dict.fromkeys(found), key=lambda f: f.level != CHANGED)


def _short(text: str, limit: int = 160) -> str:
    text = _squash(text)
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def report(name: str, found: list[Finding]) -> str:
    exact = sum(f.level == CHANGED for f in found)
    lines = [f"{name}: {exact} changed, {len(found) - exact} to check"]
    for f in found:
        lines.append(f"  {f.level:<8}{f.kind:<14}{f.message}")
        if f.level == CHECK and f.before and f.before not in f.message:
            lines.append(f"          before: {_short(f.before)}")
        if f.level == CHECK and f.after and f.after not in f.message:
            lines.append(f"          after:  {_short(f.after)}")
    return "\n".join(lines)


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def _from_git(ref: str, path: str) -> str:
    where = Path(path).resolve()
    done = subprocess.run(["git", "show", f"{ref}:./{where.name}"], cwd=where.parent,
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise OSError(f"git has no {path} at {ref}: {done.stderr.strip()}")
    return done.stdout


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="List the claims that moved between two versions of a text.")
    p.add_argument("files", nargs="+", metavar="FILE", help="ORIGINAL EDITED, or the edited files with --git")
    p.add_argument("--git", metavar="REF", help="compare each file with its version at REF, for example HEAD")
    p.add_argument("--allow", action="append", default=[], metavar="TEXT",
                   help="ignore findings that contain TEXT, for a change you asked for (repeatable)")
    p.add_argument("--strict", action="store_true", help="exit 1 on CHECK findings too")
    p.add_argument("--pairs", action="store_true",
                   help="also print each claim next to its edited version, for reading")
    p.add_argument("--json", action="store_true", help="print JSON")
    p.add_argument("--version", action="version", version=VERSION)
    args = p.parse_args(argv)
    try:
        if args.git:
            texts = [(f, _from_git(args.git, f), _read(f)) for f in args.files]
        elif len(args.files) == 2:
            texts = [(args.files[1], _read(args.files[0]), _read(args.files[1]))]
        else:
            p.error("give two files, or use --git REF FILE...")
    except (OSError, UnicodeDecodeError) as err:
        print(f"check_edit: {err}", file=sys.stderr)
        return 2
    results = [(name, compare(old, new, tuple(args.allow))) for name, old, new in texts]
    if args.json:
        data = [{"file": n, "findings": [asdict(f) for f in fs]} for n, fs in results]
        if args.pairs:
            for entry, (_, old, new) in zip(data, texts):
                entry["pairs"] = [{"before": x, "after": y} for x, y in pairs(old, new)]
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print("\n".join(report(n, fs) for n, fs in results))
        if args.pairs:
            for name, old, new in texts:
                print(f"\n{name}: claims to read side by side")
                for before, after in pairs(old, new):
                    print(f"  - before: {before}\n    after:  {after or '(no match)'}")
    bad = [f for _, fs in results for f in fs if args.strict or f.level == CHANGED]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
