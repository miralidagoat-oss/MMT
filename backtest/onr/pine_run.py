#!/usr/bin/env python3
"""Runs the indicator's own code (indicators/onr_book.pine), bar by bar, on recorded 5-minute bars.

TradingView's compiler can't be used here, so this file reads the Pine text itself: a small parser for the part of Pine v6 the
indicator uses, a translation to Python, and stand-ins for TradingView's functions (arrays, sessions, 30-minute requests, labels,
tables, alerts). Nothing of the indicator is rewritten by hand: what runs is the file that goes into TradingView. pine_check.py
then compares every trade with the backtest.

Whatever the parser or the translation doesn't know stops with an error, so a typing mistake in the Pine file can't pass
silently: unknown functions, undeclared names, wrong argument names, a value given to a name of another type.
"""
import math
import re
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

NY = ZoneInfo("America/New_York")
nan = float("nan")


class PineError(Exception):
    pass


# ------------------------------------------------------------------------------------------------ text -> tokens
TOK = re.compile(r"""\s*(?:(?P<num>\d+\.\d*(?:[eE][+-]?\d+)?|\.\d+|\d+(?:[eE][+-]?\d+)?)|(?P<str>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(?P<col>\#[0-9A-Fa-f]{8}|\#[0-9A-Fa-f]{6})
                 |(?P<name>[A-Za-z_]\w*)|(?P<op>=>|:=|\+=|-=|\*=|/=|==|!=|<=|>=|[-+*/%<>?:()\[\],.=]))""", re.X)
TYPES = {"int", "float", "bool", "string", "color", "line", "label", "box", "table", "array_float", "array_int", "array_string", "array_color", "array_bool"}


def cut_comment(s):
    q, i = None, 0
    while i < len(s):
        c = s[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'":
            q = c
        elif s.startswith("//", i):
            return s[:i].rstrip()
        i += 1
    if q:
        raise PineError(f"a text without its closing quote: {s[:80]}")
    return s.rstrip()


def tokens(s, no):
    s = re.sub(r"\barray\.new<(\w+)>", r"array.new", s)
    s = re.sub(r"\barray<(\w+)>", r"array_\1", s)
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m or m.end() == i:
            if not s[i:].strip():
                break
            raise PineError(f"line {no}: can't read {s[i:i + 30]!r}")
        k = m.lastgroup
        out.append((k, m[k]))
        i = m.end()
    return out


class Line:
    def __init__(self, no, indent, tok, raw):
        self.no, self.indent, self.tok, self.raw = no, indent, tok, raw


def read(text):
    ls = []
    for no, raw in enumerate(text.split("\n"), 1):
        if "\t" in raw:
            raise PineError(f"line {no}: a tab")
        s = cut_comment(raw)
        if not s.strip():
            continue
        ind = len(s) - len(s.lstrip())
        if ind % 4:
            raise PineError(f"line {no}: indented by {ind} spaces (Pine reads that as the line before, continued)")
        ls.append(Line(no, ind // 4, tokens(s, no), s))
    return ls


# ------------------------------------------------------------------------------------------------ tokens -> tree
class P:
    """expressions; a node is a tuple (kind, ...)"""

    def __init__(self, tok, no):
        self.t, self.i, self.no = tok, 0, no

    def err(self, what):
        raise PineError(f"line {self.no}: {what} at {' '.join(x[1] for x in self.t[self.i:self.i + 6])!r}")

    def peek(self, *ops):
        return self.i < len(self.t) and self.t[self.i][0] in ("op", "name") and self.t[self.i][1] in ops

    def take(self, op):
        if not self.peek(op):
            self.err(f"{op!r} expected")
        self.i += 1

    def end(self):
        if self.i != len(self.t):
            self.err("something is left over")

    def expr(self):
        c = self.binary(0)
        if self.peek("?"):
            self.i += 1
            a = self.expr()
            self.take(":")
            return ("if", c, a, self.expr())
        return c

    LEVELS = (("or",), ("and",), ("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*", "/", "%"))

    def binary(self, k):
        if k == len(self.LEVELS):
            return self.unary()
        a = self.binary(k + 1)
        while self.peek(*self.LEVELS[k]):
            op = self.t[self.i][1]
            self.i += 1
            a = ("bin", op, a, self.binary(k + 1))
        return a

    def unary(self):
        if self.peek("not", "-", "+"):
            op = self.t[self.i][1]
            self.i += 1
            return ("un", op, self.unary())
        return self.post(self.atom())

    def post(self, a):
        while True:
            if self.peek("."):
                self.i += 1
                a = ("attr", a, self.name())
            elif self.peek("("):
                self.i += 1
                pos, kw = [], {}
                while not self.peek(")"):
                    if self.t[self.i][0] == "name" and self.i + 1 < len(self.t) and self.t[self.i + 1] == ("op", "="):
                        n = self.name()
                        self.i += 1
                        if n in kw:
                            self.err(f"{n} given twice")
                        kw[n] = self.expr()
                    else:
                        if kw:
                            self.err("a value without a name after a named one")
                        pos.append(self.expr())
                    if not self.peek(")"):
                        self.take(",")
                self.take(")")
                a = ("call", a, pos, kw)
            elif self.peek("["):
                self.i += 1
                x = self.expr()
                self.take("]")
                a = ("hist", a, x)
            else:
                return a

    def name(self):
        if self.i >= len(self.t) or self.t[self.i][0] != "name":
            self.err("a name expected")
        self.i += 1
        return self.t[self.i - 1][1]

    def atom(self):
        if self.i >= len(self.t):
            self.err("the line ends too early")
        k, v = self.t[self.i]
        if k == "num":
            self.i += 1
            return ("num", float(v) if re.search(r"[.eE]", v) else int(v))
        if k == "str":
            self.i += 1
            return ("str", re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), v[1:-1]))
        if k == "col":
            self.i += 1
            return ("col", v)
        if k == "name":
            if v in ("if", "else", "for", "while", "switch", "var", "varip", "import", "export", "method", "type", "to", "by", "in", "and", "or"):
                self.err(f"{v!r} can't stand here")
            self.i += 1
            return ("bool", v == "true") if v in ("true", "false") else ("name", v)
        if v == "(":
            self.i += 1
            a = self.expr()
            self.take(")")
            return a
        if v == "[":
            self.i += 1
            xs = [self.expr()]
            while self.peek(","):
                self.i += 1
                xs.append(self.expr())
            self.take("]")
            return ("tuple", xs)
        self.err("can't read")


def parse(text):
    """-> list of statements: (kind, line, ...)"""
    ls = read(text)
    udts = {x.tok[1][1] for x in ls if x.tok[0] == ("name", "type") and len(x.tok) == 2}
    pos = 0

    def expr(tok, no):
        p = P(tok, no)
        a = p.expr()
        p.end()
        return a

    def block(ind):
        nonlocal pos
        out = []
        while pos < len(ls) and ls[pos].indent >= ind:
            if ls[pos].indent > ind:
                raise PineError(f"line {ls[pos].no}: indented too far")
            out.append(stmt(ind))
        return out

    def body(ind, no):
        if pos >= len(ls) or ls[pos].indent != ind:
            raise PineError(f"line {no}: nothing inside")
        return block(ind)

    def stmt(ind):
        nonlocal pos
        L = ls[pos]
        t, no = L.tok, L.no
        pos += 1
        ops = [x[1] for x in t]
        if ops[0] == "//@version":
            return ("pass", no)
        if ops[0] == "type":
            fields = []
            while pos < len(ls) and ls[pos].indent == ind + 1:
                f = ls[pos].tok
                if len(f) != 2 or f[0][1] not in TYPES:
                    raise PineError(f"line {ls[pos].no}: a field needs a type and a name")
                fields.append((f[1][1], f[0][1]))
                pos += 1
            return ("type", no, ops[1], fields)
        if ops[0] == "if":
            c, a = expr(t[1:], no), body(ind + 1, no)
            b = []
            if pos < len(ls) and ls[pos].indent == ind and ls[pos].tok[0][1] == "else":
                e = ls[pos]
                if len(e.tok) == 1:
                    pos += 1
                    b = body(ind + 1, e.no)
                else:
                    if e.tok[1][1] != "if":
                        raise PineError(f"line {e.no}: else needs its own line")
                    e.tok = e.tok[1:]
                    b = [stmt(ind)]
            return ("if", no, c, a, b)
        if ops[0] == "else":
            raise PineError(f"line {no}: else without if")
        if ops[0] == "for":
            p = P(t, no)
            p.i = 1
            v = p.name()
            p.take("=")
            a = p.binary(0)
            p.take("to")
            b = p.binary(0)
            p.end()
            return ("for", no, v, a, b, body(ind + 1, no))
        if "=>" in ops:
            k = ops.index("=>")
            if t[1] != ("op", "(") or t[k - 1] != ("op", ")"):
                raise PineError(f"line {no}: can't read this function")
            args, part = [], []
            for x in t[2:k - 1] + [("op", ",")]:
                if x == ("op", ","):
                    if part:
                        args.append((part[-1][1], part[0][1] if len(part) > 1 else None))
                    part = []
                else:
                    part.append(x)
            if t[k + 1:]:
                return ("def", no, ops[0], args, [("expr", no, expr(t[k + 1:], no))])
            return ("def", no, ops[0], args, body(ind + 1, no))
        if t[0] == ("op", "[") and ("op", "]") in t and t[t.index(("op", "]")) + 1:][:1] == [("op", "=")]:
            k = t.index(("op", "]"))
            return ("unpack", no, [x[1] for x in t[1:k] if x[1] != ","], expr(t[k + 2:], no))
        var = ops[0] == "var"
        if var:
            t, ops = t[1:], ops[1:]
        if len(t) > 2 and t[0][0] == t[1][0] == "name" and t[2] == ("op", "="):
            if ops[0] not in TYPES and ops[0] not in udts and ops[0].removeprefix("array_") not in udts:
                raise PineError(f"line {no}: unknown type {ops[0]!r}")
            return ("decl", no, var, ops[0], ops[1], expr(t[3:], no))
        if len(t) > 1 and t[0][0] == "name" and t[1] == ("op", "="):
            return ("decl", no, var, None, ops[0], expr(t[2:], no))
        if var:
            raise PineError(f"line {no}: can't read this declaration")
        if len(t) > 1 and t[0][0] == "name" and t[1][0] == "op" and t[1][1] in (":=", "+=", "-=", "*=", "/="):
            return ("set", no, ops[0], ops[1], expr(t[2:], no))
        return ("expr", no, expr(t, no))

    out = block(0)
    if pos != len(ls):
        raise PineError(f"line {ls[pos].no}: can't read the structure")
    return out


# ------------------------------------------------------------------------------------------------ TradingView's functions
def _bisect_tables():
    a, b = [], []
    for y in range(2005, 2045):
        for m, n, off in ((3, 2, 240), (11, 1, 300)):            # second Sunday of March, first Sunday of November, 2 AM
            d = date(y, m, 1)
            d += timedelta(days=(6 - d.weekday()) % 7 + 7 * (n - 1))
            a.append(int((datetime(d.year, d.month, d.day, 2) - datetime(1970, 1, 1)).total_seconds() // 60) + (300 if m == 3 else 240))
            b.append(off)
    return a, b


_TR, _OFF = _bisect_tables()                                      # in UTC minutes


def ny_minutes(ms):
    u = int(ms) // 60000
    return u - _OFF[bisect_right(_TR, u) - 1]


def to_ms(ny):
    """New York wall-clock minutes since 1970 -> UTC milliseconds"""
    u = ny + 300
    off = _OFF[bisect_right(_TR, u) - 1]
    return (ny + off) * 60000


_D0 = date(1970, 1, 1)


class Cache(dict):
    def __missing__(self, k):
        d = _D0 + timedelta(days=k)
        v = self[k] = (d.year, d.month, d.day, d.isoweekday() % 7 + 1)
        return v


_DAY = Cache()


def isna(x):
    return x is None or x != x


def rnd(x, nd=0):
    if isna(x):
        return x
    f = 10.0 ** nd
    return math.floor(x * f + 0.5) / f


def tostring(x, fmt=None):
    if isinstance(x, str):
        return x
    if isna(x):
        return "NaN"
    if isinstance(x, bool):
        return "true" if x else "false"
    if fmt == "mintick":
        v = math.floor(x / 0.25 + 0.5) * 0.25
        return f"{v:.2f}"
    if fmt is None:
        return str(x) if isinstance(x, int) else f"{x:.10f}".rstrip("0").rstrip(".")
    nd = {"#": 0, "#.#": 1, "#.##": 2}[fmt]
    s = f"{abs(rnd(abs(x), nd)):.{nd}f}"
    if nd:
        s = s.rstrip("0").rstrip(".")
    return ("-" if x < 0 and float(s) != 0 else "") + s


def local(ms, tz):
    """minutes since 1970 on that time zone's clock"""
    return ny_minutes(ms) - {"America/New_York": 0, "America/Los_Angeles": 180}[tz]


def format_time(ms, fmt, tz):
    m = local(ms, tz)
    y, mo, d, w = _DAY[m // 1440]
    h, mi = m % 1440 // 60, m % 60
    if "EEE" in fmt or "MMM" in fmt:
        a, b = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")[w - 1], ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[mo - 1]
        return {"EEE h:mm a": f"{a} {h % 12 or 12}:{mi:02d} {'PM' if h > 11 else 'AM'}", "MMM d": f"{b} {d}"}[fmt]
    return fmt.replace("yyyy", f"{y:04d}").replace("MM", f"{mo:02d}").replace("dd", f"{d:02d}").replace("HH", f"{h:02d}").replace("mm", f"{mi:02d}")


class Obj:
    """a box, a line, a label, a colour: only its values are kept"""
    __slots__ = ("kind", "v")

    def __init__(self, kind, v):
        self.kind, self.v = kind, v


class Names:
    def __init__(self, what, **v):
        self.__dict__.update(v)
        self._what = what

    def __getattr__(self, n):
        raise PineError(f"{self._what}.{n} is not known here")


# names of the arguments, so that a wrong one is found
ARGS = {
    "indicator": "title shorttitle overlay format precision scale max_bars_back timeframe timeframe_gaps explicit_plot_zorder max_lines_count max_labels_count max_boxes_count max_polylines_count dynamic_requests behind_chart",
    "input.string": "defval title options tooltip inline group confirm display active", "input.float": "defval title minval maxval step tooltip inline group confirm display active",
    "input.int": "defval title minval maxval step tooltip inline group confirm display active", "input.bool": "defval title tooltip inline group confirm display active",
    "input.symbol": "defval title tooltip inline group confirm display active",
    "box.new": "left top right bottom border_color border_width border_style extend xloc bgcolor text text_size text_color text_halign text_valign text_wrap text_font_family force_overlay text_formatting",
    "line.new": "x1 y1 x2 y2 xloc extend color style width force_overlay",
    "label.new": "x y text xloc yloc color style textcolor size textalign tooltip text_font_family force_overlay text_formatting",
    "table.new": "position columns rows bgcolor frame_color frame_width border_color border_width force_overlay",
    "table.cell": "table_id column row text width height text_color text_halign text_valign text_size bgcolor tooltip text_font_family text_formatting",
    "table.merge_cells": "table_id start_column start_row end_column end_row", "table.clear": "table_id start_column start_row end_column end_row",
    "plot": "series title color linewidth style trackprice histbase offset join editable show_last display format precision force_overlay linestyle",
    "alertcondition": "condition title message", "alert": "message freq",
    "request.security": "symbol timeframe expression gaps lookahead ignore_invalid_symbol currency calc_bars_count",
    "ticker.modify": "tickerid session adjustment backadjustment settlement_as_close",
}
ARGS = {k: v.split() for k, v in ARGS.items()}


class World:
    """what one run sees and leaves behind"""

    def __init__(self, bars, sec, inputs=None, tf=5, now=None):
        self.bars, self.sec, self.inputs, self.tf = bars, sec, dict(inputs or {}), tf
        self.used, self.meta = {}, {}
        self.logs, self.alerts, self.labels, self.tables, self.boxes = [], [], [], {}, []
        self.now = now


def make_input(W, kind):
    names = ARGS["input." + kind]

    def f(*a, **k):
        v = dict(zip(names, a))
        for n in k:
            if n in v:
                raise PineError(f"input {v.get('title')}: {n} twice")
        v.update(k)
        t = v["title"] if "inline" not in v else f"{v['group']}/{v['title']}"        # inputs in one line share their names from group to group
        if t in W.meta:
            raise PineError(f"two inputs are called {t!r}")
        W.meta[t] = dict(v, kind=kind)
        x = W.inputs.get(t, v["defval"])
        W.used[t] = x
        if kind == "string" and "options" in v:
            if v["defval"] not in v["options"]:
                raise PineError(f"input {t}: the default isn't one of the options")
            if x not in v["options"]:
                raise PineError(f"input {t}: {x!r} isn't one of the options")
        if kind == "bool" and not isinstance(x, bool) or kind == "int" and (isinstance(x, bool) or not isinstance(x, int)):
            raise PineError(f"input {t}: {x!r} is no {kind}")
        return float(x) if kind == "float" else x
    return f


# ------------------------------------------------------------------------------------------------ tree -> Python
SERIES = ("open", "high", "low", "close", "time", "time_close", "bar_index")
SIMPLE = {"math.max": "max", "math.min": "min", "math.abs": "abs", "math.sqrt": "math.sqrt", "math.floor": "math.floor", "math.ceil": "math.ceil", "math.round": "R.round", "int": "int", "float": "float",
          "na": "isna", "str.tostring": "tostring", "str.format_time": "format_time", "timestamp": "R.timestamp", "hour": "R.hour", "minute": "R.minute", "year": "R.year", "month": "R.month",
          "dayofmonth": "R.dayofmonth", "dayofweek": "R.dayofweek", "array.new": "R.anew", "array.from": "R.afrom", "array.push": "R.apush", "array.shift": "R.ashift", "array.size": "len",
          "array.get": "R.aget", "array.set": "R.aset", "array.avg": "R.aavg", "color.new": "R.colnew", "box.new": "R.boxnew", "line.new": "R.linenew", "label.new": "R.labelnew", "box.set_right": "R.setright",
          "line.set_x2": "R.setx2", "table.new": "R.tablenew", "table.cell": "R.cell", "table.merge_cells": "R.merge", "table.clear": "R.clear", "alert": "R.alert", "alertcondition": "R.acond",
          "plot": "R.plot", "indicator": "R.indicator", "str.split": "R.split", "str.length": "len", "str.contains": "R.contains", "ticker.modify": "R.modify", "input.string": "R.in_string", "input.float": "R.in_float", "input.int": "R.in_int", "input.bool": "R.in_bool", "input.symbol": "R.in_symbol"}
VALUES = {"timeframe.isminutes": "True", "timeframe.multiplier": "R.tf", "syminfo.tickerid": "'CHART'", "syminfo.ticker": "R.ticker", "barstate.islast": "R.last", "barstate.isconfirmed": "R.confirmed", "timenow": "R.now", "barstate.isfirst": "(i == 0)", "barstate.isrealtime": "R.realtime", "format.mintick": "'mintick'",
          "alert.freq_once_per_bar_close": "'bar'", "barmerge.lookahead_on": "'on'", "backadjustment.on": "'on'", "dayofweek.sunday": "1", "dayofweek.monday": "2", "dayofweek.tuesday": "3", "dayofweek.wednesday": "4",
          "dayofweek.thursday": "5", "dayofweek.friday": "6", "dayofweek.saturday": "7"}
WORDS = {"display": "none pane all status_line price_scale data_window", "color": "white gray red lime yellow orange aqua navy purple green blue teal silver black maroon olive fuchsia", "size": "tiny small normal large huge auto",
         "position": "top_right top_left top_center middle_left middle_center middle_right bottom_left bottom_center bottom_right",
         "label": "style_label_up style_label_down style_none", "plot": "style_linebr style_line", "text": "align_left align_center align_right align_top align_bottom"}


class Gen:
    def __init__(self, tree):
        self.out, self.tree = [], tree
        self.glob, self.var, self.funcs, self.udt = {}, set(), {}, {}
        self.hist = set()
        self.sec = []
        self.nsec = 0
        self.scopes = [self.glob]
        self.fn = None

    def err(self, no, what):
        raise PineError(f"line {no}: {what}")

    # ---- names and types
    def lookup(self, n):
        for s in reversed(self.scopes):
            if n in s:
                return s[n]
        return None

    def declare(self, no, n, typ):
        for k, s in enumerate(reversed(self.scopes)):
            if n in s:
                self.err(no, f"{n} is declared twice" if k == 0 else f"{n} hides an outer {n}")
        if n in self.funcs or n in SERIES:
            self.err(no, f"{n} is already a function or a built-in name")
        self.scopes[-1][n] = typ

    def typ(self, a, no):
        """the type of an expression, as far as it matters here: int float bool string color na obj tuple"""
        k = a[0]
        if k == "num":
            return "int" if isinstance(a[1], int) else "float"
        if k in ("str", "bool"):
            return {"str": "string", "bool": "bool"}[k]
        if k == "col":
            return "color"
        if k == "name":
            if a[1] == "na":
                return "na"
            if a[1] in SERIES:
                return "int" if a[1] in ("time", "time_close", "bar_index") else "float"
            if a[1] == "timenow":
                return "int"
            t = self.lookup(a[1])
            if t is None:
                self.err(no, f"{a[1]} is not declared")
            return t
        if k == "un":
            t = self.typ(a[2], no)
            if a[1] == "not":
                if t != "bool":
                    self.err(no, f"'not' before a value of type {t}")
                return "bool"
            if t not in ("int", "float"):
                self.err(no, f"{a[1]!r} before a value of type {t}")
            return t
        if k == "bin":
            x, y = self.typ(a[2], no), self.typ(a[3], no)
            if a[1] in ("and", "or"):
                if x != "bool" or y != "bool":
                    self.err(no, f"{a[1]!r} between {x} and {y}")
                return "bool"
            if a[1] in ("==", "!=", "<", ">", "<=", ">="):
                nums = {"int", "float"}
                if not (x in nums and y in nums or x == y == "string" and a[1] in ("==", "!=") or x == y == "bool" and a[1] in ("==", "!=")):
                    self.err(no, f"{a[1]!r} between {x} and {y}")
                return "bool"
            if a[1] == "+" and x == y == "string":
                return "string"
            if not {x, y} <= {"int", "float"}:
                self.err(no, f"{a[1]!r} between {x} and {y}")
            return "float" if a[1] == "/" or "float" in (x, y) else "int"
        if k == "if":
            if self.typ(a[1], no) != "bool":
                self.err(no, "the question before '?' is not true/false")
            x, y = self.typ(a[2], no), self.typ(a[3], no)
            if x == y:
                return x
            if {x, y} <= {"int", "float"}:
                return "float"
            if "na" in (x, y):
                return y if x == "na" else x
            self.err(no, f"the two sides of ':' are {x} and {y}")
        if k == "hist":
            if self.typ(a[2], no) != "int":
                self.err(no, "history needs a whole number")
            return self.typ(a[1], no)
        if k == "tuple":
            return ("tuple", tuple(self.typ(x, no) for x in a[1]))
        if k == "attr":
            n = self.dotted(a)
            if n in VALUES:
                return "string" if VALUES[n].startswith("'") else "bool" if n in ("timeframe.isminutes", "barstate.islast", "barstate.isconfirmed", "barstate.isfirst", "barstate.isrealtime") else "int"
            if n and n.split(".")[0] in WORDS and n.split(".")[1] in WORDS[n.split(".")[0]].split() and self.lookup(n.split(".")[0]) is None:
                return "color" if n.startswith("color.") else "string"
            t = self.typ(a[1], no)
            if t in self.udt:
                f = dict(self.udt[t])
                if a[2] not in f:
                    self.err(no, f"{t} has no field {a[2]}")
                return f[a[2]]
            self.err(no, f"{n or a[2]} is not known")
        if k == "call":
            n = self.dotted(a[1])
            if n in self.funcs:
                return self.funcs[n]["ret"]
            pos = [self.typ(x, no) for x in a[2]]
            if n in ("math.max", "math.min", "math.abs"):
                if not set(pos) <= {"int", "float"}:
                    self.err(no, f"{n} of {pos}")
                return "float" if "float" in pos else "int"
            if n in ("math.sqrt", "array.avg", "input.float", "float"):
                return "float"
            if n in ("math.floor", "math.ceil", "math.round", "int", "timestamp", "hour", "minute", "year", "month", "dayofmonth", "dayofweek", "array.size", "str.length", "input.int"):
                return "int"
            if n in ("na", "input.bool", "str.contains"):
                return "bool"
            if n in ("str.tostring", "str.format_time", "input.string", "input.symbol", "ticker.modify"):
                return "string"
            if n == "str.split":
                return "array_string"
            if n in ("array.get", "array.shift"):
                t = pos[0]
                if not (isinstance(t, str) and t.startswith("array_")):
                    self.err(no, f"{n} on {t}")
                return t[6:]
            if n == "color.new":
                return "color"
            if n in ("box.new", "line.new", "label.new", "table.new"):
                return n.split(".")[0]
            if n == "request.security":
                return self.typ(a[2][2], no)
            if n and n.endswith(".new") and n[:-4] in self.udt:
                return n[:-4]
            if n == "array.from":
                return "array_" + (pos[0] if len(set(pos)) == 1 else "float")
            if n == "array.new":
                return "array_any"
            return "void"
        raise PineError(str(a)[:80])

    def fits(self, no, want, got, what):
        if want == got or got == "na" and want != "bool" or want == "float" and got == "int" or got == "array_any" and str(want).startswith("array_"):
            return
        self.err(no, f"{what}: a {want} can't take a {got}")

    @staticmethod
    def dotted(a):
        if a[0] == "name":
            return a[1]
        if a[0] == "attr":
            b = Gen.dotted(a[1])
            return b and f"{b}.{a[2]}"
        return None

    # ---- expressions
    def ex(self, a, no):
        k = a[0]
        if k == "num":
            return repr(a[1])
        if k == "str":
            return repr(a[1])
        if k == "bool":
            return repr(a[1])
        if k == "col":
            return repr(a[1])
        if k == "tuple":
            return "(" + ", ".join(self.ex(x, no) for x in a[1]) + ",)"
        if k == "name":
            n = a[1]
            if n == "na":
                return "nan"
            if n in SERIES:
                return "B." + n
            if n == "timenow":
                return "R.now"
            if self.lookup(n) is None:
                self.err(no, f"{n} is not declared")
            return "v_" + n
        if k == "un":
            return f"({'not ' if a[1] == 'not' else a[1]}{self.ex(a[2], no)})"
        if k == "bin":
            return f"({self.ex(a[2], no)} {a[1]} {self.ex(a[3], no)})"
        if k == "if":
            return f"({self.ex(a[2], no)} if {self.ex(a[1], no)} else {self.ex(a[3], no)})"
        if k == "hist":
            if a[1][0] != "name" or a[2][0] != "num" or a[2][1] != 1:
                self.err(no, "only name[1] is supported here")
            n = a[1][1]
            if n in SERIES:
                return f"B.prev_{n}"
            self.hist.add((self.fn, n))
            return f"h_{self.fn or ''}_{n}[0]"
        if k == "attr":
            n = self.dotted(a)
            if n in VALUES:
                return VALUES[n]
            h = n.split(".") if n else [""]
            if h[0] in WORDS and len(h) == 2 and h[1] in WORDS[h[0]].split() and self.lookup(h[0]) is None:
                return repr(n)
            return f"{self.ex(a[1], no)}.{a[2]}"
        if k == "call":
            n = self.dotted(a[1])
            pos = a[2]
            if n in ARGS:
                got = dict(zip(ARGS[n], pos))
                if len(pos) > len(ARGS[n]):
                    self.err(no, f"{n}: too many values")
                for q in a[3]:
                    if q not in ARGS[n]:
                        self.err(no, f"{n} has no {q}")
                    if q in got:
                        self.err(no, f"{n}: {q} given twice")
            if n == "request.security":
                f = pos[2]
                if f[0] != "call" or self.dotted(f[1]) not in self.funcs or f[2] or f[3]:
                    self.err(no, "request.security: only a function without values")
                self.sec.append((self.ex(pos[0], no), self.ex(pos[1], no), self.dotted(f[1]), self.ex(a[3]["lookahead"], no)))
                self.nsec += 1
                return f"R.secval({self.nsec - 1})"
            args = [self.ex(x, no) for x in pos] + [f"{q}={self.ex(x, no)}" for q, x in a[3].items()]
            if n in self.funcs:
                F = self.funcs[n]
                if a[3] or len(pos) != len(F["args"]):
                    self.err(no, f"{n} needs {len(F['args'])} values")
                for (an, at), x in zip(F["args"], pos):
                    if at:
                        self.fits(no, at, self.typ(x, no), f"{n}, {an}")
                return f"f_{n}(" + ", ".join(args) + ")"
            if n and n.endswith(".new") and n[:-4] in self.udt:
                fl = self.udt[n[:-4]]
                if len(pos) != len(fl):
                    self.err(no, f"{n} needs {len(fl)} values")
                for (an, at), x in zip(fl, pos):
                    self.fits(no, at, self.typ(x, no), f"{n}, {an}")
                return f"Obj_{n[:-4]}(" + ", ".join(args) + ")"
            if n not in SIMPLE:
                self.err(no, f"{n} is not known here")
            self.typ(a, no)
            return SIMPLE[n] + "(" + ", ".join(args) + ")"
        raise PineError(str(a)[:80])

    # ---- statements
    def put(self, d, s):
        self.out.append("    " * d + s)

    def block(self, body, d, ret=False):
        """ret: the last statement's value is the block's value"""
        for q, s in enumerate(body):
            self.stmt(s, d, ret and q == len(body) - 1)

    def rettype(self, body):
        s = body[-1]
        if s[0] == "expr":
            return self.typ(s[2], s[1])
        if s[0] == "if":
            return self.rettype(s[3])
        return self.typ(("name", s[4] if s[0] == "decl" else s[2]), s[1])

    def stmt(self, s, d, ret):
        k, no = s[0], s[1]
        if k == "pass":
            return
        if k == "type":
            if d != 1:
                self.err(no, "a type belongs at the top")
            self.udt[s[2]] = s[3]
            names = ", ".join(n for n, _ in s[3])
            self.put(1, f"class Obj_{s[2]}:")
            self.put(2, f"__slots__ = ({', '.join(repr(n) for n, _ in s[3])},)")
            self.put(2, f"def __init__(self, {names}):")
            self.put(3, f"{', '.join('self.' + n for n, _ in s[3])} = {names}")
            return
        if k == "decl":
            var, typ, n, e = s[2:]
            got = self.typ(e, no)
            if typ:
                self.fits(no, typ, got, n)
            elif got == "na":
                self.err(no, f"{n} needs a type")
            code = self.ex(e, no)
            self.declare(no, n, typ or got)
            if var:
                key = f"{self.fn or ''}_{n}"
                self.var.add((self.fn, n))
                if self.fn:
                    self.put(d, f"if 'i_{key}' not in ST: ST['i_{key}'] = True; v_{n} = {code}")
                    self.put(d, f"else: v_{n} = ST['{key}']")
                else:
                    self.put(d, f"if first: v_{n} = {code}")
            else:
                self.put(d, f"v_{n} = {code}")
            if ret:
                self.put(d, f"return v_{n}")
            return
        if k == "unpack":
            got = self.typ(s[3], no)
            if not isinstance(got, tuple) or len(got[1]) != len(s[2]):
                self.err(no, "the number of names doesn't fit")
            code = self.ex(s[3], no)
            for n, t in zip(s[2], got[1]):
                self.declare(no, n, t)
            self.put(d, ", ".join("v_" + n for n in s[2]) + " = " + code)
            return
        if k == "set":
            n, op, e = s[2:]
            t = self.lookup(n)
            if t is None:
                self.err(no, f"{n} is not declared")
            if self.fn and n not in self.local:
                self.err(no, f"a function can't change the outer {n}")
            got = self.typ(e, no)
            if op == ":=":
                self.fits(no, t, got, n)
                self.put(d, f"v_{n} = {self.ex(e, no)}")
            else:
                self.fits(no, t, self.typ(("bin", op[0], ("name", n), e), no), n)
                self.put(d, f"v_{n} = (v_{n} {op[0]} {self.ex(e, no)})")
            if ret:
                self.put(d, f"return v_{n}")
            return
        if k == "if":
            if self.typ(s[2], no) != "bool":
                self.err(no, "the condition is not true/false")
            self.put(d, f"if {self.ex(s[2], no)}:")
            self.scoped(s[3], d + 1, ret)
            if s[4]:
                self.put(d, "else:")
                self.scoped(s[4], d + 1, ret)
            elif ret:
                self.put(d, "return nan")
            return
        if k == "for":
            for x in (s[3], s[4]):
                if self.typ(x, no) != "int":
                    self.err(no, "a loop counts in whole numbers")
            self.put(d, f"for v_{s[2]} in R.rng({self.ex(s[3], no)}, {self.ex(s[4], no)}):")
            self.scopes.append({})
            self.declare(no, s[2], "int")
            if self.fn:
                self.local.add(s[2])
            self.block(s[5], d + 1)
            self.scopes.pop()
            return
        if k == "def":
            if d != 1:
                self.err(no, "a function belongs at the top")
            n, args, body = s[2:]
            if n in self.funcs or n in self.glob:
                self.err(no, f"{n} is declared twice")
            self.fn = n
            self.local = {a for a, _ in args} | self.names(body)
            self.scopes.append({a: t for a, t in args})
            if any(t is None for _, t in args):
                raise PineError(f"line {no}: give every value of {n} a type")
            mark = len(self.out)
            self.put(1, f"def f_{n}({', '.join('v_' + a for a, _ in args)}):")
            self.block(body, 2, True)
            typ = self.rettype(body)
            self.scopes.pop()
            self.fn = None
            vs = [m for f, m in self.var if f == n]
            hs = [m for f, m in self.hist if f == n]
            local_h = [m for m in hs if m in self.local]
            for m in set(hs) - set(local_h):                       # the history of a global read inside a function
                self.hist.discard((n, m))
                self.hist.add((None, m))
            if set(hs) - set(local_h):
                for q in range(mark, len(self.out)):
                    for m in set(hs) - set(local_h):
                        self.out[q] = self.out[q].replace(f"h_{n}_{m}[0]", f"h__{m}[0]")
            if vs or local_h:                                      # what the function remembers from call to call
                keep = "; ".join([f"ST['{n}_{m}'] = v_{m}" for m in vs])
                new = [self.out[mark], f"        h = ST.setdefault('{n}_h', {{{', '.join(repr(m) + ': nan' for m in local_h)}}})"]
                for x in self.out[mark + 1:]:
                    for m in local_h:
                        x = x.replace(f"h_{n}_{m}[0]", f"h['{m}']")
                    if x.strip().startswith("return "):
                        ind = x[:len(x) - len(x.lstrip())]
                        new.append(f"{ind}out = {x.strip()[7:]}")
                        if keep:
                            new.append(ind + keep)
                        for m in local_h:
                            new.append(f"{ind}h['{m}'] = v_{m}")
                        new.append(ind + "return out")
                    else:
                        new.append(x)
                self.out[mark:] = new
            self.funcs[n] = dict(args=args, ret=typ, state=bool(vs or local_h))
            return
        if k == "expr":
            t = self.typ(s[2], no)
            self.put(d, ("return " if ret else "") + self.ex(s[2], no))
            if ret and t == "void":
                self.err(no, "the function gives nothing back")
            return
        raise PineError(str(s)[:80])

    def names(self, body):
        out = set()
        for s in body:
            if s[0] == "decl":
                out.add(s[4])
            elif s[0] == "unpack":
                out |= set(s[2])
            elif s[0] == "if":
                out |= self.names(s[3]) | self.names(s[4])
            elif s[0] == "for":
                out |= {s[2]} | self.names(s[5])
        return out

    def scoped(self, body, d, ret):
        self.scopes.append({})
        self.block(body, d, ret)
        self.scopes.pop()

    def run(self):
        self.block(self.tree, 1)
        return self


def translate(text):
    """-> Python source of  make(R, B, ST, first): the functions, and of  bar(...)"""
    g = Gen(parse(text)).run()
    tops = g.out
    gl = sorted(g.glob)
    # functions first (they read the globals), then the bar's statements
    fun, main, i = [], [], 0
    while i < len(tops):
        if tops[i].startswith("    def ") or tops[i].startswith("    class "):
            j = i + 1
            while j < len(tops) and tops[j].startswith("        "):
                j += 1
            fun += tops[i:j]
            i = j
        else:
            main.append(tops[i])
            i += 1
    hist = sorted(m for f, m in g.hist if f is None)
    src = ["def program(R, B, ST, N):"]
    src += [f"    v_{n} = nan" for n in gl]
    src += [f"    h__{n} = [nan]" for n in hist]
    src += fun
    src.append("    for i in range(N):")
    src.append("        first = i == 0")
    src.append("        R.step(i)")
    src += ["    " + x for x in main]
    src += [f"        h__{n}[0] = v_{n}" for n in hist]
    src.append("    return {" + ", ".join(f"'{n}': v_{n}" for n in gl) + "}")
    for i, x in enumerate(src):                                    # every closed trade, not only the last 30
        if x.startswith("    def f_f_log(") and len(g.funcs["f_log"]["args"]) > 1:
            src[i] = x + "\n        TRADES.append((" + ", ".join("v_" + a for a, _ in g.funcs["f_log"]["args"][1:]) + "))"
        if x.startswith("    def f_f_done("):                      # the friend's indicator (round 70): every account's closed trade
            src[i] = x + "\n        TRADES.append((B.time, v_k, v_tKind[v_k], v_tSide[v_k], v_tN[v_k], v_tEnt[v_k], v_tStp[v_k], v_tTgt[v_k], v_px, v_why, v_tBe[v_k]))"
    return "\n".join(src), g


class Bars:
    """one feed: New York wall-clock minutes and prices"""
    ticker = "NQ1!"

    def __init__(self, t, o, h, l, c, tf):
        self.t, self.tf = np.asarray(t, np.int64), tf
        self.o, self.h, self.l, self.c = (np.asarray(x, float).tolist() for x in (o, h, l, c))
        self.ms = [to_ms(int(x)) for x in self.t]

    def grouped(self, m):
        """bars of m minutes from these"""
        k = self.t // m
        a = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
        o, h, l, c = (np.asarray(x) for x in (self.o, self.h, self.l, self.c))
        b = np.r_[a[1:], len(k)] - 1
        return Bars(k[a] * m, o[a], np.maximum.reduceat(h, a), np.minimum.reduceat(l, a), c[b], m)

    def cut(self, a, b):
        x = object.__new__(Bars)
        x.t, x.tf = self.t[a:b], self.tf
        x.o, x.h, x.l, x.c, x.ms = (v[a:b] for v in (self.o, self.h, self.l, self.c, self.ms))
        return x


class Now:
    """the current bar"""
    prev_close = prev_time_close = prev_time = prev_open = prev_high = prev_low = prev_bar_index = nan
    open = high = low = close = time = time_close = nan
    bar_index = -1


class Runtime:
    def __init__(self, W, bars, last=True, running=False):
        self.W, self.b, self.B, self.tf, self.n = W, bars, Now(), bars.tf, len(bars.t)
        self.last, self.now, self.ticker = False, 0, bars.ticker
        self.want_last = last
        self.running, self.confirmed = running, True      # running: the chart's last bar has not closed yet
        self.realtime = False                             # the last bar of a run with a clock (now) is a live one
        self.secarr, self.i = [], -1
        for k in ("string", "float", "int", "bool", "symbol"):
            setattr(self, "in_" + k, self.once(make_input(W, k)))

    @staticmethod
    def once(f):
        """an input is read once; later bars give the same value"""
        store = {}

        def g(*a, **k):
            t = (k.get("title", a[1] if len(a) > 1 else None), k.get("group"))
            if t not in store:
                store[t] = f(*a, **k)
            return store[t]
        return g

    def step(self, i):
        B, b = self.B, self.b
        B.prev_close, B.prev_time, B.prev_time_close, B.prev_open, B.prev_high, B.prev_low, B.prev_bar_index = B.close, B.time, B.time_close, B.open, B.high, B.low, (nan if i == 0 else i - 1)
        B.open, B.high, B.low, B.close, B.time, B.bar_index = b.o[i], b.h[i], b.l[i], b.c[i], b.ms[i], i
        B.time_close = b.ms[i] + b.tf * 60000
        self.i = i
        self.last = self.want_last and i == self.n - 1
        self.confirmed = not (self.running and i == self.n - 1)
        self.realtime = i == self.n - 1 and self.W.now is not None
        self.now = self.W.now if self.W.now is not None else B.time_close

    def secval(self, k):
        return self.secarr[k][self.i]

    # numbers, arrays, time
    @staticmethod
    def round(x):
        return nan if isna(x) else math.floor(x + 0.5)

    @staticmethod
    def rng(a, b):
        return range(a, b + 1) if b >= a else range(a, b - 1, -1)

    @staticmethod
    def anew(size=0, v=nan):
        return [v] * size

    @staticmethod
    def afrom(*a):
        return list(a)

    @staticmethod
    def apush(a, x):
        a.append(x)

    @staticmethod
    def ashift(a):
        return a.pop(0)

    @staticmethod
    def aget(a, i):
        if not 0 <= i < len(a):
            raise PineError(f"array index {i} of {len(a)}")
        return a[i]

    @staticmethod
    def aset(a, i, x):
        if not 0 <= i < len(a):
            raise PineError(f"array index {i} of {len(a)}")
        a[i] = x

    @staticmethod
    def aavg(a):
        return sum(a) / len(a)

    @staticmethod
    def split(s, by):
        return s.split(by)

    @staticmethod
    def contains(s, x):
        return x in s

    @staticmethod
    def timestamp(tz, y, m, d, h, mi):
        assert tz == "America/New_York"
        return to_ms(((date(y, m, d) - _D0).days * 24 + h) * 60 + mi)

    @staticmethod
    def hour(t, tz):
        return local(t, tz) % 1440 // 60

    @staticmethod
    def minute(t, tz):
        return local(t, tz) % 60

    @staticmethod
    def year(t, tz):
        return _DAY[local(t, tz) // 1440][0]

    @staticmethod
    def month(t, tz):
        return _DAY[local(t, tz) // 1440][1]

    @staticmethod
    def dayofmonth(t, tz):
        return _DAY[local(t, tz) // 1440][2]

    @staticmethod
    def dayofweek(t, tz):
        return _DAY[local(t, tz) // 1440][3]

    # drawing: kept as data
    def colnew(self, c, t):
        return c

    def boxnew(self, left, top, right, bottom, **k):
        x = Obj("box", [left, top, right, bottom])
        self.W.boxes.append(x)
        return x

    def linenew(self, x1, y1, x2, y2, **k):
        return Obj("line", [x1, y1, x2, y2])

    def labelnew(self, x, y, text, **k):
        self.W.labels.append((self.B.time, y, text, k.get("tooltip", ""), k.get("color")))

    @staticmethod
    def setright(b, x):
        b.v[2] = x

    @staticmethod
    def setx2(b, x):
        b.v[2] = x

    def tablenew(self, position, columns, rows, **k):
        t = Obj("table", dict(position=position, columns=columns, rows=rows, cells={}))
        self.W.tables[len(self.W.tables)] = t
        return t

    def cell(self, t, c, r, text, **k):
        if not (0 <= c < t.v["columns"] and 0 <= r < t.v["rows"]):
            raise PineError(f"table cell {c}, {r} is outside its {t.v['columns']} x {t.v['rows']} table")
        if not isinstance(text, str):
            raise PineError("a table cell needs text")
        t.v["cells"][c, r] = (text, k.get("text_color"))

    def merge(self, *a):
        return None

    def clear(self, t, *a):
        t.v["cells"].clear()

    def alert(self, m, freq):
        self.W.alerts.append((self.B.time, m))

    def acond(self, *a):
        return None

    def plot(self, *a, **k):
        return None

    def indicator(self, *a, **k):
        self.W.title = a[0]

    def modify(self, sym, backadjustment=None):
        return sym


_SRC = {}


def run(text, bars, sec, inputs=None, now=None, last=True, running=False):
    """text: the Pine file; bars: Bars of the chart; sec: {symbol: Bars} for the 30-minute requests ('CHART' = the chart's own);
    running: the last bar is still forming (barstate.isconfirmed is false on it).
    Returns (World, the last values of all variables)."""
    if text not in _SRC:
        src, g = translate(text)
        _SRC[text] = compile(src, "indicator", "exec"), g, src
    code, g, _ = _SRC[text]
    ns = dict(math=math, nan=nan, isna=isna, tostring=tostring, format_time=format_time)
    exec(code, ns)
    W = World(bars, sec, inputs, bars.tf, now)
    R = Runtime(W, bars, last, running)
    # the 30-minute requests: the function runs on that feed's own bars; with lookahead on, a chart bar sees the value of the
    # 30-minute bar it lies in (the functions give back their value one bar late, so nothing of that bar's own is used)
    for sym, tf, fn, la in g.sec:
        assert la == "'on'"
        s = "CHART" if sym == "'CHART'" else W.inputs.get("symbol", "ES")
        feed = sec[s]
        assert int(eval(tf)) == feed.tf
        key = (s, fn, id(feed), text)
        if key not in _SECCACHE:
            only = translate_function(text, fn)
            ns2 = dict(math=math, nan=nan, isna=isna, tostring=tostring, format_time=format_time)
            exec(only, ns2)
            W2 = World(feed, {}, {}, feed.tf)
            R2 = Runtime(W2, feed, False)
            _SECCACHE[key] = np.array(ns2["only"](R2, R2.B, {}, len(feed.t)), float)
        v = _SECCACHE[key]
        j = np.searchsorted(feed.t, bars.t, "right") - 1
        R.secarr.append(np.where(j >= 0, v[np.maximum(j, 0)], nan).tolist())
    W.trades = []
    ns["TRADES"] = W.trades
    out = ns["program"](R, R.B, {}, len(bars.t))
    W.vars = out
    return W


_SECCACHE = {}


def translate_function(text, fn):
    """the source of a loop that calls one function a bar and lists what it gives back"""
    src, g = translate(text)
    L = src.split("\n")
    heads = [i for i, x in enumerate(L) if x.startswith("    def f_") or x.startswith("    class ") or x.startswith("    for i in range(N)")]
    funs = []
    for a, b in zip(heads, heads[1:]):
        funs += L[a:b]
    gl = [x for x in L[1:heads[0]]]
    gl += [f"    v_{q[4]} = {q[5][1]!r}" for q in g.tree if q[0] == "decl" and not q[2] and q[5][0] in ("str", "num", "bool")]           # constants the function reads
    return compile("\n".join(["def only(R, B, ST, N):"] + gl + ["    out = []"] + funs + ["    for i in range(N):", "        R.step(i)", f"        out.append(f_{fn}())", "    return out"]), fn, "exec")


def load(path, tf=5):
    z = np.load(path)
    return Bars(z["t"], z["o"], z["h"], z["l"], z["c"], tf)
