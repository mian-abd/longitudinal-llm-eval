"""Is a model's final maths answer the same as the key? No outside packages; nothing from a reply is ever executed.

An answer is read from the last \\boxed{...}, else after the last "answer is" or "Answer:". It is right if the text matches after tidying, or if both sides
have the same shape (tuple, interval, set, list, matrix) and every part has the same value. Values are exact fractions where possible;
formulas are compared at four whole-number points. Usage: python3 python/math_check.py   (self-test)"""
import cmath, json, math, os, re
from fractions import Fraction as F

NAMES = {"pi": math.pi, "infty": math.inf}
FUN = {"sin": cmath.sin, "cos": cmath.cos, "tan": cmath.tan, "ln": cmath.log, "arctan": cmath.atan, "arcsin": cmath.asin, "arccos": cmath.acos}


def extract(text):
    t = text or ""
    for s in reversed([m.end() for m in re.finditer(r"\\boxed\s*\{", t)]):
        d = 1
        for i in range(s, len(t)):
            d += (t[i] == "{") - (t[i] == "}")
            if d == 0:
                return t[s:i].strip() or None
    c = re.findall(r"(?i:answer\s*(?:is\s*:?|:))\s*(.+)", t)
    return c[-1].replace("**", "").strip().rstrip(".").strip() or None if c else None


def tidy(s):
    s = str(s).strip().replace("\u2212", "-").replace("$", "").replace("\\\\", ";")
    s = re.sub(r"(?<=\S)\s*(\\q?quad\s*)*\\text\s*\{\s*(for|if|where|when|with)\b.*$", "", s, flags=re.S) if "cases" not in s else s   # "..., for x > 3"
    s = re.sub(r"\\(left|right|displaystyle|bigl|bigr|Big|big)(?![a-z])|\\[!;:]|\\,|~", "", s)
    s = re.sub(r"\\(text|mathrm|textbf|mathbf|mbox|operatorname)\s*\{([^{}]*)\}", r" \2 ", s)
    s = s.replace("dfrac", "frac").replace("tfrac", "frac").replace("{,}", ",").replace("\\quad", " ")
    s = re.sub(r"\^\s*\{?\s*\\circ\s*\}?|\\degree|\u00b0|\\?%|\\(?=\s)", "", s)
    s = re.sub(r"\s+(degrees?|units?|square units|percent|inches|cm|dollars)\s*(\^\s*\{?\d\}?)?\s*$", "", s)
    return re.sub(r"\.$", "", s.strip()).strip()


class Bad(Exception):
    pass


class Parser:
    """Recursive descent over a small part of LaTeX. var: value of each letter."""

    def __init__(self, s, var):
        self.t = re.findall(r"\\[a-zA-Z]+|\d+\.\d+|\.\d+|\d+|[a-zA-Z]|[-+*/^!(){}\[\]_|]", s)
        if len("".join(self.t)) != len(re.sub(r"\s+", "", s)):
            raise Bad("symbol")
        self.i, self.v = 0, var

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, x=None):
        c = self.peek()
        if c is None or (x and c != x):
            raise Bad("expected " + str(x))
        self.i += 1
        return c

    def run(self):
        v = self.sum()
        if self.peek() is not None:
            raise Bad("rest")
        return v

    def sum(self):
        v = self.product()
        while self.peek() in ("+", "-"):
            v = v + self.product() if self.take() == "+" else v - self.product()
        return v

    def product(self):
        sign = 1
        while self.peek() in ("+", "-"):
            sign = -sign if self.take() == "-" else sign
        mixed = re.fullmatch(r"\d+", self.peek() or "") and self.i + 1 < len(self.t) and self.t[self.i + 1] == "\\frac"
        v = self.power()
        if mixed:                                                               # 1\frac{12}{13} is a mixed number
            w = self.power()
            v = v + w if isinstance(w, F) and 0 < w < 1 else v * w
        while True:
            c = self.peek()
            if c in ("*", "\\cdot", "\\times"):
                self.take(); v = v * self.signed()
            elif c in ("/", "\\div"):
                self.take(); v = self.div(v, self.signed())
            elif c is not None and (c in "({" or re.fullmatch(r"[a-zA-Z0-9.]+|\\[a-zA-Z]+", c)):
                v = v * self.power()
            else:
                return sign * v

    def signed(self):
        if self.peek() == "-":
            self.take(); return -self.power()
        return self.power()

    @staticmethod
    def div(a, b):
        if b == 0:
            raise Bad("zero")
        return a / b

    def power(self):
        v = self.atom()
        while self.peek() in ("^", "!"):
            if self.take() == "!":
                if not (isinstance(v, F) and v.denominator == 1 and 0 <= v <= 300):
                    raise Bad("factorial")
                v = F(math.factorial(int(v)))
            else:
                e = self.group()
                if abs(e) > 400 or (isinstance(v, F) and v.numerator.bit_length() + v.denominator.bit_length() > 4000):
                    raise Bad("size")
                if v == 0 and (isinstance(e, complex) or e <= 0):
                    raise Bad("zero power")
                v = v ** int(e) if isinstance(e, F) and e.denominator == 1 else complex(v) ** complex(e)
        return v

    def group(self):                                                             # {..}, or one symbol as in \frac12 and x^2
        if self.peek() == "{":
            self.take(); v = self.sum(); self.take("}"); return v
        if self.peek() == "-":
            self.take(); return -self.group()
        c = self.peek() or ""
        if re.fullmatch(r"\d\d+", c):
            self.t[self.i:self.i + 1] = list(c)
        return self.atom()

    def atom(self):
        c = self.take()
        if c in ("(", "{", "["):
            v = self.sum(); self.take({"(": ")", "{": "}", "[": "]"}[c]); return v
        if re.fullmatch(r"\d*\.?\d+", c):
            return F(c)
        if c == "\\frac":
            a = self.group(); return self.div(a, self.group())
        if c == "\\sqrt":
            n = 2
            if self.peek() == "[":
                self.take(); n = self.sum(); self.take("]")
            v = self.group()
            if isinstance(v, F) and n == 2 and v >= 0 and math.isqrt(v.numerator) ** 2 == v.numerator and math.isqrt(v.denominator) ** 2 == v.denominator:
                return F(math.isqrt(v.numerator), math.isqrt(v.denominator))
            v = complex(v); return -((-v) ** (1 / complex(n))) if n == 3 and v.imag == 0 and v.real < 0 else v ** (1 / complex(n))
        if c == "\\log":
            b = 10
            if self.peek() == "_":
                self.take(); b = self.group()
            return cmath.log(complex(self.power())) / cmath.log(complex(b))
        if c[1:] in FUN and c[0] == "\\":
            return FUN[c[1:]](complex(self.power()))
        if c[1:] in NAMES and c[0] == "\\":
            return complex(NAMES[c[1:]]) if c != "\\infty" else NAMES["infty"]
        if len(c) == 1 and c.isalpha():
            if c == "i":
                return 1j
            return self.v[c]
        raise Bad(c)


POINTS = [{c: F((7 * k * k + 3 * k * j + 5 * j) % 17 + 5) for j, c in enumerate("abcdefghjklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")} for k in (1, 2, 3, 5)]


def values(s):
    out = []
    for v in (POINTS if re.search(r"(?<![\\a-zA-Z])[a-hj-zA-Z](?![a-zA-Z])", s) else POINTS[:1]):
        out.append(Parser(s, v).run())
    return out


def close(a, b):
    if isinstance(a, F) and isinstance(b, F):
        return a == b
    a, b = complex(a), complex(b)
    if math.isinf(abs(a)) or math.isinf(abs(b)):
        return a == b
    return abs(a - b) <= 1e-8 * max(1, abs(a), abs(b))


def value_same(a, b):
    n = lambda s: re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s) if re.fullmatch(r"-?\d{1,3}(,\s*\d{3})+(\.\d+)?", s) else s
    a, b = n(a), n(b)
    if re.sub(r"\s+", "", a) == re.sub(r"\s+", "", b):
        return True
    try:
        return all(close(x, y) for x, y in zip(values(a), values(b)))
    except (Bad, ZeroDivisionError, OverflowError, ValueError, TypeError, KeyError, RecursionError):
        return False


def split(s, seps):
    """Split at separators that are outside all brackets."""
    out, d, last, i = [], 0, 0, 0
    while i < len(s):
        d += (s[i] in "([{") - (s[i] in ")]}")
        for q in seps:
            if d == 0 and s.startswith(q, i):
                out.append(s[last:i]); i += len(q) - 1; last = i + 1; break
        i += 1
    return [x.strip() for x in out + [s[last:]]]


def shape(s):
    """(kind, parts): 'list' is unordered; brackets of a tuple or interval are part of the kind."""
    s = re.sub(r"\\begin\{[pb]matrix\}(.*?)\\end\{[pb]matrix\}", lambda m: "(" + re.sub(r";|&", ",", m.group(1).strip().strip(";")) + ")", s, flags=re.S).strip()
    s = re.sub(r"\\langle", "(", s); s = re.sub(r"\\rangle", ")", s)
    u = split(s, ["\\cup"])
    if len(u) > 1:
        return "union", u
    m = re.fullmatch(r"\\\{(.*)\\\}", s, re.S)
    if m:
        return "set", split(m.group(1), [","])
    if re.fullmatch(r"[(\[].*[)\]]", s, re.S) and len(split(s, [","])) == 1:
        p = split(s[1:-1], [","])
        if len(p) > 1:
            return s[0] + s[-1], p
    if re.fullmatch(r"-?\d{1,3}(,\s*\d{3})+(\.\d+)?", s):
        return "one", [s]
    if re.match(r"\\pm", s):
        return "set", [s[3:], "-(" + s[3:] + ")"]
    p = split(s, [" or ", " and ", ","]); p = [x for x in p if x]
    return ("set", p) if len(p) > 1 else ("one", [s])


WORDS = {"doesnotexist": "notexist", "dne": "notexist", "none": "notexist", "undefined": "notexist", "nosolution": "notexist", "\\varnothing": "\\emptyset", "\\{\\}": "\\emptyset", "+\\infty": "\\infty"}


def same(a, b):
    if a is None or b is None or len(str(a)) > 600:
        return False
    a, b = tidy(a), tidy(b)
    cut = lambda s: re.sub(r"^\s*(?:[a-zA-Z](?:\([a-z]\))?|\\[a-z]+)\s*(?:=|\\in)\s*", "", s)
    w = lambda s: (lambda z: WORDS.get(z.lower(), z))(re.sub(r"\s+", "", s))
    a, b = cut(a), cut(b)
    if w(a) == w(b) or (re.fullmatch(r"[A-Za-z ]{4,}", a) and w(a).lower() == w(b).lower()):
        return True
    (ka, pa), (kb, pb) = shape(a), shape(b)
    if len(pa) != len(pb) or ka != kb:
        return False
    if ka in ("set", "union"):
        left = list(pb)
        for x in pa:
            h = next((y for y in left if (value_same(cut(x), cut(y)) if ka == "set" else same(x, y))), None)
            if h is None:
                return False
            left.remove(h)
        return True
    return all(value_same(x, y) for x, y in zip(pa, pb))


def selftest():
    good = [("1/2", "\\frac{1}{2}"), ("0.5", "\\frac12"), ("x^2+x-1", "x(x+1)-1"), ("1,\\!296,\\!540", "1296540"), ("14{,}916", "14,916"), ("5,\\,-11", "-11, 5"), ("8 or 56", "56, 8"), ("(-\\infty,-4)\\cup(6,\\infty)", "(6, \\infty) \\cup (-\\infty, -4)"),
            ("\\begin{pmatrix} 1/5 \\\\ -18/5 \\end{pmatrix}", "\\begin{pmatrix} \\frac{1}{5} \\\\ -\\frac{18}{5} \\end{pmatrix}"), ("118^{\\circ}", "118"), ("178\\%", "178"), ("1\\frac{12}{13}", "\\frac{25}{13}"), ("y=-3x-3", "-3x-3"), ("\\pm 1", "1, -1"), ("9/\\sqrt{5}", "\\frac{9\\sqrt{5}}{5}"),
            ("(6-3x+2y)(6-3x-5y)", "(2y - 3x + 6)(6 - 5y - 3x)"), ("\\frac{5}{13}- \\frac{i}{13}", "\\frac{5-i}{13}"), ("100! + 101", "101+100!"), ("9\\cdot 10^{n-2}", "\\frac{9 \\cdot 10^{n}}{100}"), ("\\sqrt{2}/2", "\\frac{1}{\\sqrt 2}"), ("[0, 90^\\circ]", "[0^\\circ,90^\\circ]"),
            ("2+\\log_5 4", "\\log_5 100"), ("\\text{MAKE}", "make"), ("5^{2/3}", "\\sqrt[3]{25}"), ("\\{-1\\} \\cup [0,7)", "[0,7)\\cup\\{-1\\}"), ("\\text{A, D, F, G, H}", "A,D,F,G,H"), ("2\\times(2^n-2)/3+1", "\\frac{2^{n+1}-1}{3}"), ("270,\\!000", "\\$270{,}000".replace("\\$", ""))]
    wrong = [("1/2", "1/3"), ("100! + 101", "100! + 102"), ("(1,2)", "[1,2]"), ("(1,2)", "(2,1)"), ("8 or 56", "8"), ("x+1", "x+2"), ("0.333", "1/3"), ("\\sqrt{2}", "1.41"), ("n+1", "m+1"), ("10^{10^{10}}", "1"), ("(300!)^{400}", "2"), ("", "0"), ("\\infty", "-\\infty"), ("4-4i", "4+4i"), ("CAKE", "MAKE"), ("A", "B")]
    for a, b in good:
        assert same(a, b) and same(b, a), (a, b)
    for a, b in wrong:
        assert not same(a, b) and not same(b, a), (a, b)
    for t, v in (("so \\boxed{\\frac{1}{2}}.", "\\frac{1}{2}"), ("\\boxed{3} then \\boxed{4}", "4"), ("The answer is 7.", "7"), ("**Answer:** $5$", "$5$"), ("\\boxed{", None), ("no idea", None), (None, None)):
        assert extract(t) == v, (t, extract(t))
    f = "data/math_perturb/items.jsonl"
    if os.path.exists(f):
        R = [json.loads(l) for l in open(f)]; K = ("original", "simple", "hard"); odd = []
        for r in R:
            for k in K:
                assert same(r[k][1], r[k][1]) and same(extract("\\boxed{" + r[k][1] + "}"), r[k][1]), r[k][1]
                for p in shape(tidy(re.sub(r"^y=", "", r[k][1])))[1]:
                    try: values(p)
                    except Exception: odd.append((r["id"], k, r[k][1].strip()))
            clash = [(x, y) for x, y in (("original", "simple"), ("original", "hard")) if same(r[x][1], r[y][1])]
            if clash: print("same key in two forms:", r["id"], clash, r["original"][1])
        print("keys that can only be matched as text:", sorted(set(odd)))
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest()
