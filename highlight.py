"""Syntax highlighting for the read/review mode.

Flet's TextField is plain text, so code cannot be colored while typing.
This module powers the separate *colored view*: it tokenizes Python source
with the standard ``tokenize`` module and builds an ``ft.Text`` whose spans
use the VS Code Dark+ palette (and a Light+ palette for the light theme).

Coverage invariant: the spans of every line concatenate back to the exact
source line — positions are sliced from the original text, never rebuilt
from token strings. Broken/incomplete code never raises: full-source
tokenizing falls back to per-line tokenizing, and lines that still fail
are shown plain.
"""

import io
import keyword
import token
import tokenize

import flet as ft

MAX_HIGHLIGHT_CHARS = 100_000

DARK = {
    "keyword": "#569CD6",
    "control": "#C586C0",
    "string": "#CE9178",
    "number": "#B5CEA8",
    "comment": "#6A9955",
    "func": "#DCDCAA",
    "class": "#4EC9B0",
    "name": "#9CDCFE",
    "decorator": "#DCDCAA",
    "plain": "#D4D4D4",
    "lineno": "#858585",
    "bg": "#1E1E1E",
}

LIGHT = {
    "keyword": "#0000FF",
    "control": "#AF00DB",
    "string": "#A31515",
    "number": "#098658",
    "comment": "#008000",
    "func": "#795E26",
    "class": "#267F99",
    "name": "#001080",
    "decorator": "#795E26",
    "plain": "#000000",
    "lineno": "#999999",
    "bg": "#FFFFFF",
}

CONTROL_KEYWORDS = {
    "if", "elif", "else", "for", "while", "try", "except", "finally",
    "with", "as", "pass", "break", "continue", "raise", "yield",
    "async", "await", "global", "nonlocal", "assert", "del",
    "in", "is", "not", "and", "or",
}

_SKIP_PREV = {tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT}
_STRING_TYPES = {token.STRING}
for _name in ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END"):
    if hasattr(token, _name):
        _STRING_TYPES.add(getattr(token, _name))


def _classify(tok, prev_sig, next_sig, in_decorator):
    ttype, tstring = tok.type, tok.string
    if ttype == tokenize.COMMENT:
        return "comment"
    if ttype in _STRING_TYPES:
        return "string"
    if ttype == tokenize.NUMBER:
        return "number"
    if ttype == tokenize.NAME:
        if in_decorator:
            return "decorator"
        if prev_sig == "def":
            return "func"
        if prev_sig == "class":
            return "class"
        if tstring in CONTROL_KEYWORDS:
            return "control"
        if tstring in keyword.kwlist or tstring in keyword.softkwlist:
            return "keyword"
        if next_sig == "(":
            return "func"
        return "name"
    if ttype == tokenize.OP:
        if in_decorator and tstring == ".":
            return "decorator"
        return "plain"
    if ttype == tokenize.ERRORTOKEN:
        return "string" if tstring.strip()[:1] in ("'", '"') else "plain"
    return "plain"


def _marks_from_tokens(toks, lines, row_offset=0):
    """Return {row_index: [(start_col, end_col, kind)]} sliced on the source."""
    marks = {}
    prev_sig = None
    in_decorator = False
    sig_tokens = [t for t in toks if t.type not in _SKIP_PREV
                  and t.type != tokenize.ENDMARKER]
    next_of = {}
    for i, t in enumerate(sig_tokens):
        next_of[id(t)] = sig_tokens[i + 1].string if i + 1 < len(sig_tokens) else None
    for tok in toks:
        if tok.type == tokenize.NEWLINE:
            prev_sig = None
            in_decorator = False
            continue
        if tok.type in (tokenize.ENDMARKER,):
            continue
        if tok.type == tokenize.OP and tok.string == "@":
            srow, scol = tok.start
            line_text = lines[row_offset + srow - 1] if 0 <= row_offset + srow - 1 < len(lines) else ""
            if line_text[:scol].strip() == "":
                in_decorator = True
        kind = _classify(tok, prev_sig, next_of.get(id(tok)), in_decorator)
        if tok.type not in _SKIP_PREV and tok.type != tokenize.NEWLINE:
            prev_sig = tok.string
        if tok.type in (tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE,
                        tokenize.NL, tokenize.ENDMARKER):
            continue
        (srow, scol), (erow, ecol) = tok.start, tok.end
        for row in range(srow, erow + 1):
            r = row_offset + row - 1
            if r < 0 or r >= len(lines):
                continue
            line_len = len(lines[r])
            a = scol if row == srow else 0
            b = ecol if row == erow else line_len
            a = max(0, min(a, line_len))
            b = max(0, min(b, line_len))
            if b > a:
                marks.setdefault(r, []).append((a, b, kind))
    return marks


def color_lines(code: str):
    """Split code into lines of (text, kind) segments with exact coverage."""
    lines = code.split("\n")
    marks = None
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(code).readline))
        marks = _marks_from_tokens(toks, lines)
    except Exception:
        marks = {}
        for i, line in enumerate(lines):
            try:
                toks = list(tokenize.generate_tokens(io.StringIO(line).readline))
                for r, segs in _marks_from_tokens(toks, lines, row_offset=i).items():
                    marks.setdefault(r, []).extend(segs)
            except Exception:
                continue
    result = []
    for i, line in enumerate(lines):
        segs = sorted(marks.get(i, []))
        pieces = []
        pos = 0
        for a, b, kind in segs:
            if a > pos:
                pieces.append((line[pos:a], "plain"))
            if b > pos:
                pieces.append((line[max(a, pos):b], kind))
                pos = b
        if pos < len(line):
            pieces.append((line[pos:], "plain"))
        merged = []
        for text, kind in pieces:
            if not text:
                continue
            if merged and merged[-1][1] == kind:
                merged[-1] = (merged[-1][0] + text, kind)
            else:
                merged.append((text, kind))
        result.append(merged)
    return result


def build_view(code: str, font_size: int, dark: bool = True,
               word_wrap: bool = True) -> ft.Control:
    """A scrollable, selectable, colored read-only view of the code."""
    pal = DARK if dark else LIGHT
    mono = ft.TextStyle(font_family="monospace")
    if len(code) > MAX_HIGHLIGHT_CHARS:
        text = ft.Text(
            value=code, size=font_size, selectable=True,
            no_wrap=not word_wrap,
            style=ft.TextStyle(font_family="monospace", color=pal["plain"]),
        )
    else:
        spans = []
        for i, pieces in enumerate(color_lines(code)):
            spans.append(ft.TextSpan(
                f"{i + 1:>4}  ",
                style=ft.TextStyle(font_family="monospace", color=pal["lineno"]),
            ))
            for piece_text, kind in pieces:
                spans.append(ft.TextSpan(
                    piece_text,
                    style=ft.TextStyle(font_family="monospace",
                                       color=pal[kind]),
                ))
            spans.append(ft.TextSpan("\n", style=mono))
        text = ft.Text(
            spans=spans, size=font_size, selectable=True,
            no_wrap=not word_wrap, style=mono,
        )
    inner = text if word_wrap else ft.Row(
        controls=[text], scroll=ft.ScrollMode.AUTO
    )
    return ft.Container(
        bgcolor=pal["bg"],
        padding=ft.Padding(left=8, right=8, top=8, bottom=8),
        expand=True,
        content=ft.Column(
            controls=[inner], scroll=ft.ScrollMode.AUTO, expand=True
        ),
    )
