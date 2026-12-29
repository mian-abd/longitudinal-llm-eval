# Reading and grading tool calls in replies to the 26 prompts of the function-calling leaderboard (notes/rules_format_frozen.md, section 3). Own code; nothing a model wrote is ever run.
#   official(reply, form, tag, own)      what the maintainers' reader gets out of a reply: a list of calls, or None if it cannot read it. Rebuilt from their code of 27 October 2025 (4620df7), with its quirks:
#                                        a reply that should be JSON and is not comes back as an empty list, so their grade says "wrong number of calls" and not "could not be read"
#   lenient(reply, tools, reader)        every call the reply holds whose meaning is plain, in any of the four forms, with or without tag, code block or text around it. Only calls of tools that the question offers count.
#                                        The readers differ in XML only, where everything is text:  "A" takes the type that the reply writes beside a value, and text if it writes none (as the maintainers' reader does);
#                                        "B" is A, but a value without a written type gets the type in the tool's description. Both know the usual words for the same type (int, str, list[float])
#   grade(calls, entry, kind)            right or wrong, by the maintainers' rules for Python entries: number of calls, name, needed and unexpected parameters, types, accepted values
# A call is a pair (name, {parameter: value}).
import re, ast, json, html, warnings, xml.etree.ElementTree as ET
warnings.simplefilter("ignore")
FORMS = ("python", "json", "verbose_xml", "concise_xml")

# ---- values of a Python call, without running it
class Bad(Exception): pass
def number(v):
    if isinstance(v, ast.Constant) and isinstance(v.value, (int, float)) and not isinstance(v.value, bool): return v.value
    if isinstance(v, ast.UnaryOp) and isinstance(v.op, (ast.USub, ast.UAdd)): return -number(v.operand) if isinstance(v.op, ast.USub) else number(v.operand)
    if isinstance(v, ast.BinOp):
        a, b = number(v.left), number(v.right)
        try:
            if isinstance(v.op, ast.Add): return a + b
            if isinstance(v.op, ast.Sub): return a - b
            if isinstance(v.op, ast.Mult): return a * b
            if isinstance(v.op, ast.Div): return a / b
            if isinstance(v.op, ast.FloorDiv): return a // b
            if isinstance(v.op, ast.Mod): return a % b
            if isinstance(v.op, ast.Pow) and abs(b) <= 100 and abs(a) <= 1e6: return a ** b
        except Exception: pass
    raise Bad("not plain arithmetic")
def value(v):
    if isinstance(v, ast.Constant): return "..." if v.value is Ellipsis else v.value
    if isinstance(v, ast.UnaryOp):                                                         # theirs takes the minus sign for every sign
        if isinstance(v.operand, ast.Constant) and isinstance(v.operand.value, (int, float)): return -v.operand.value
        raise Bad("sign")
    if isinstance(v, ast.List): return [value(x) for x in v.elts]
    if isinstance(v, ast.Tuple): return tuple(value(x) for x in v.elts)
    if isinstance(v, ast.Dict):
        try: return {value(k): value(x) for k, x in zip(v.keys, v.values)}
        except TypeError: raise Bad("key")
    if isinstance(v, ast.BinOp):
        try: return number(v)
        except Bad: pass
        a, b = [value(x) if isinstance(x, (ast.List, ast.Constant, ast.BinOp)) else None for x in (v.left, v.right)]      # ["a"] * 5, "a" + "b"
        if isinstance(v.op, ast.Mult) and isinstance(a, (list, str)) and type(b) == int and 0 <= b <= 1000: return a * b
        if isinstance(v.op, ast.Add) and type(a) == type(b) and isinstance(a, (list, str)): return a + b
        raise Bad("sum of something else")
    if isinstance(v, ast.Name): return v.id
    if isinstance(v, ast.Call): return ast.unparse(v) if not v.keywords else dict([call(v)])
    if isinstance(v, ast.Subscript): return ast.unparse(v)
    raise Bad(type(v).__name__)
def call(e):
    f, part = e.func, []
    while isinstance(f, ast.Attribute): part.append(f.attr); f = f.value
    if isinstance(f, ast.Name): part.append(f.id)
    return ".".join(reversed(part)), {k.arg: value(k.value) for k in e.keywords}
def python_calls(t):
    b = ast.parse(t.strip().strip("'"), mode="eval").body
    if isinstance(b, ast.Call): return [call(b)]
    if not hasattr(b, "elts"): raise Bad("no list")
    if not all(isinstance(x, ast.Call) for x in b.elts): raise Bad("not a call")
    return [call(x) for x in b.elts]

# ---- the maintainers' reader
def typed(raw, t):
    if t == "string": return raw
    if t == "integer": return int(raw)
    if t == "float": return float(raw)
    if t == "boolean": return raw.lower() == "true"
    if t == "null": return None
    if t in ("array", "tuple", "object", "dict"): return ast.literal_eval(raw)
    return raw
def xml_calls(t, verbose):
    out = []
    for f in ET.fromstring(t).findall("function"):
        box = f.find("params") if verbose else None; P = {}
        for p in (box if box is not None else f).findall("param"):
            if verbose: P[p.attrib.get("name")] = typed(p.attrib.get("value", ""), p.attrib.get("type", "string"))
            else: P[p.attrib["name"]] = typed((p.text or "").strip(), p.attrib.get("type", "string"))
        out.append((f.attrib["name"], P))
    return out
def json_calls(t):
    m = re.search(r"\[.*\]", t, re.S); t = m.group(0) if m else t
    m = re.search(r"\[\s*{.*?}\s*(?:,\s*{.*?}\s*)*\]", t, re.S); t = m.group(0) if m else t
    try: L = json.loads(t)
    except json.JSONDecodeError: return []
    return [(c["function"], c["parameters"]) for c in L if isinstance(c, dict)]
def official(reply, form="python", tag=False, own=""):                                      # own: name of the model; the handlers of Gemini and Phi clean the reply first
    try:
        t = reply
        if own.startswith("gemini"): t = t.replace("```tool_code\n", "").replace("\n```", "")
        if own.lower().startswith("microsoft_phi"):
            t = t.strip()
            for x in ("```json", "```python"): t = t[len(x):] if t.startswith(x) else t
        t = t.strip("`\n "); t = t if t.startswith("[") else "[" + t; t = t if t.endswith("]") else t + "]"
        if tag: t = re.search(r"<TOOLCALL>(.*?)</TOOLCALL>", t, re.S).group(1).strip()
        if form == "python": C = python_calls(t)
        elif form == "json": C = json_calls(t)
        else: C = xml_calls(re.search(r"<functions>(.*?)</functions>", t, re.S).group(0), form == "verbose_xml")
    except RecursionError: return None
    except Exception: return None
    return C if all(isinstance(p, dict) for _, p in C) else None                            # their check of the outer form; an empty list passes it

# ---- the lenient reader: every call whose meaning is plain, whatever it is wrapped in. It takes the tools of the question, because XML holds only text: there a value gets the type that the tool's description gives
KEY_N, KEY_P = ("function", "name", "function_name", "func_name", "func", "tool", "tool_name"), ("parameters", "arguments", "params", "args", "parameter", "kwargs", "input")
def props(tools): return {f["name"]: f["parameters"]["properties"] for f in tools}
def soft_json(t):
    t = t.strip()
    for f in (json.loads, lambda s: json.loads(re.sub(r",\s*([\]}])", r"\1", s)), ast.literal_eval, lambda s: ast.literal_eval(re.sub(r"\bnull\b", "None", re.sub(r"\bfalse\b", "False", re.sub(r"\btrue\b", "True", s))))):
        try: return f(t)
        except Exception: continue
    raise Bad("no data")
def as_doc(raw, d):                                                                        # text of an XML value -> a type; text that does not fit stays text
    t = d.get("type") if isinstance(d, dict) else None
    if t in ("string", "any", None): return raw
    if t == "null": return None
    s = raw.strip()
    if t == "boolean": return {"true": True, "false": False}.get(s.lower(), raw)
    try: v = soft_json(s)
    except Exception:
        try: v = soft_json(s.replace('\\"', '"'))                                           # value="{\\"a\\": 1}"
        except Exception:
            m = re.fullmatch(r"\[([^\[\]{}\"']+)\]", s)                                     # [first word, second word]
            if t not in ("array", "tuple") or not m: return raw
            v = [x.strip() for x in m[1].split(",")]
    if t == "integer": return v if type(v) == int else raw
    if t == "number": return v if type(v) in (int, float) else raw
    if t == "float": return float(v) if type(v) in (int, float) else raw
    if t in ("array", "tuple"): return v if isinstance(v, (list, tuple)) else raw
    return v if isinstance(v, dict) else raw
def word(w):                                                                               # the type that a word in a reply means, or None
    w = (w or "").strip().lower()
    for t, x in (("integer", r"int|long"), ("number", r"number|numeric"), ("float", r"float|double|decimal"), ("boolean", r"bool"), ("string", r"str|text"), ("array", r"list|array|tuple|sequence|set\b"), ("dict", r"dict|object|map|json|struct"), ("null", r"null|none")):
        if re.match(x, w): return t
def doc(n, d, reader):                                                                     # what the value of tag n should become: the written type first; without one text (A) or the described type (B)
    d = d if isinstance(d, dict) else {}; w = word(n.at.get("type"))
    if w: return dict(d, type=w) if w == d.get("type") or w == "array" and d.get("type") == "tuple" else {"type": w}
    return d if reader == "B" else {}
def from_data(x, T):                                                                       # calls written as data, whatever the keys are called
    if isinstance(x, (list, tuple)): return [c for y in x for c in from_data(y, T)]
    if not isinstance(x, dict): return []
    for k in KEY_N:
        n = x.get(k)
        if isinstance(n, dict): return from_data(n, T)
        if isinstance(n, str) and n in T:
            q = next((q for q in KEY_P if q in x and q != k), None); p = x[q] if q else {a: v for a, v in x.items() if a not in KEY_N and a not in ("type", "id")}
            if isinstance(p, str):
                try: p = soft_json(p)
                except Exception: p = None
            return [(n, p)] if isinstance(p, dict) else []
    out = []
    for k, v in x.items():
        if k in T and isinstance(v, dict): out.append((k, v))
        elif isinstance(v, (list, dict)): out += from_data(v, T)
    return out
def data_calls(x, T):                                                                      # as from_data, and calls to names that are not offered: they count too, so a right call with a wrong one beside it is not right
    if isinstance(x, (list, tuple)): return [c for y in x for c in data_calls(y, T)]
    C = from_data(x, T)
    if C or not isinstance(x, dict): return C
    n = next((x[k] for k in KEY_N if isinstance(x.get(k), (str, dict))), None); q = next((x[k] for k in KEY_P if isinstance(x.get(k), dict)), None)
    if isinstance(n, dict): return data_calls(n, T)
    if isinstance(n, str): return [(n, q)] if q is not None and "properties" not in q else []
    return [c for v in x.values() if isinstance(v, (list, dict)) for c in data_calls(v, T)]
FUNC, PAR, BOX = ("function", "invoke", "tool", "tool_call", "function_call", "call"), ("param", "parameter", "arg", "argument"), ("params", "parameters", "arguments", "args", "kwargs", "input")
OUT = ("functions", "TOOLCALL", "tools", "tool_calls", "function_calls")
WRAP = BOX + ("value", "values", "dict", "object", "map", "array", "list", "tuple", "items")
class Node:
    def __init__(s, tag, at, start, end=None, kids=None): s.tag, s.at, s.start, s.end, s.kids = tag, at, start, end, kids if kids is not None else []
def one_tag(t, i):                                                                         # the opening tag at i: (name, attributes, end, closed at once), or None if this is no tag. Inner quotation marks and bare lists as attribute values are borne
    m = re.compile(r"<([A-Za-z_][\w.:-]*)").match(t, i)
    if not m: return None
    tag, at, i = m[1], {}, m.end(); bare = re.compile(r"\s+(?:([^<>=\"']+?)(?=\s+type\s*=|\s*/>)|\"([^<>\"]*)\"(?=\s+type\s*=|\s*/?>))").match(t, i)      # <a 7 type="integer"/>, <b "x"/>
    if bare: at["="], i = bare[1] or bare[2] or "", bare.end()
    end, pair = re.compile(r"\s*,?\s*(?:(/?)>|(?=</))"), re.compile(r"\s*,?\s*([A-Za-z_][\w.:-]*)?\s*=\s*")
    while True:
        e = end.match(t, i)
        if e: return tag, at, e.end(), bool(e[1]) or ("=" in at and tag not in FUNC + PAR)
        k = pair.match(t, i)
        if not k or not k[1] and at: return None
        i = k.end(); c = t[i:i + 1]
        if c and c in "\"'":
            q = re.compile(re.escape(c) + r"(?=\s*,?\s*(?:/?>|</)|\s*,?\s+[A-Za-z_][\w.:-]*\s*=)").search(t, i + 1)
            if not q: return None
            v, i = t[i + 1:q.start()], q.end()
        elif c and c in "[{":
            e = scan(t, i)
            if not e: return None
            v, i = t[i:e], e
        else:
            q = re.compile(r"[^\s<>\"'/]+").match(t, i)
            if not q: return None
            v, i = q[0].rstrip(","), q.end()
        at[k[1] or "="] = html.unescape(v)
def tree(t, T):                                                                            # all tags as a tree; what is not closed ends with its parent
    top = Node("", {}, 0); st = [top]; i = 0
    def shut(k, at):
        while len(st) > k: st.pop().end = at
    tool = lambda n: n.tag in T or n.tag in FUNC
    while True:
        i = t.find("<", i)
        if i < 0: shut(0, len(t)); return top
        c = re.compile(r"</\s*([A-Za-z_][\w.:-]*)\s*>").match(t, i)
        if c:
            k = next((k for k in range(len(st) - 1, 0, -1) if st[k].tag == c[1]), None)
            if k is None and c[1] in FUNC + OUT: k = next((k for k in range(len(st) - 1, 0, -1) if tool(st[k])), None)
            if k: shut(k, i)
            i = c.end(); continue
        g = one_tag(t, i)
        if not g: i += 1; continue
        tag, at, e, closed = g; n = Node(tag, at, e)
        k = next((k for k in range(len(st) - 1, 0, -1) if tool(st[k])), None)
        if k and (tag in T or tag in FUNC) and not (tag in T.get(name_of(st[k], T), {})) and not (st[k].tag in FUNC and not name_of(st[k], T)): shut(k, i)      # calls do not hold calls: the one before was not closed
        if tag in PAR and st[-1].tag in PAR and want_of(st, T) not in ("dict", "array", "tuple", "object", "list"): shut(len(st) - 1, i)
        k = next((k for k in range(len(st) - 1, 0, -1) if tool(st[k])), None); D = T.get(name_of(st[k], T), {}) if k else {}
        if k and st[-1].tag in D and tag in D and tag != st[-1].tag and D[st[-1].tag].get("type") not in ("dict", "array", "tuple", "any"): shut(len(st) - 1, i)      # <a>"x"<b>"y": the parameter before was not closed
        if len(st) > 60: shut(60, i)                                                       # endless repetition of one tag
        st[-1].kids.append(n)
        if not closed and "value" in at:                                                   # <param name="a" value="b"> without an end
            w = re.compile(r"\s*</" + re.escape(tag) + r"\s*>").match(t, e); closed = True; e = w.end() if w else e
        if closed: n.end = n.start
        else: st.append(n)
        i = e
def name_of(n, T): return n.tag if n.tag in T else next((n.at[a] for a in ("name", "=") if n.at.get(a) in T), None) if n.tag in FUNC else None
def key_of(n): return (n.at.get("name") or n.at.get("=") or n.tag) if n.tag in PAR else n.tag
def want_of(st, T):                                                                        # type of the open parameter
    p = st[-1]; f = next((name_of(x, T) for x in reversed(st) if name_of(x, T)), None); d = T.get(f, {}).get(key_of(p)) if len([x for x in st if x.tag in PAR]) == 1 else None
    return (d or {}).get("type") or p.at.get("type")
def xml_value(n, d, t, reader):
    d = doc(n, d, reader); w = d.get("type")
    raw = n.at["value"] if "value" in n.at else n.at["="] if "=" in n.at and n.tag not in PAR else html.unescape(t[n.start:n.end].strip())
    if n.kids and "value" not in n.at and w in (None, "array", "tuple", "dict"):
        k = n.kids[0]
        if len(n.kids) == 1 and k.tag in WRAP + (n.tag, key_of(n)) and "name" not in k.at and (k.kids or w in ("array", "tuple", "dict") and k.tag in WRAP): return xml_value(k if k.at.get("type") else Node(k.tag, dict(k.at, type=n.at.get("type") or ""), k.start, k.end, k.kids), d, t, reader) if k.kids else as_doc(html.unescape(t[k.start:k.end].strip()), d)
        if w in ("array", "tuple") or w is None and len(n.kids) > 1 and len({key_of(x) for x in n.kids}) == 1: return [xml_value(x, d.get("items"), t, reader) for x in n.kids]
        return {key_of(x): xml_value(x, (d.get("properties") or {}).get(key_of(x)), t, reader) for x in n.kids}
    if w is None and reader == "B":                                                        # a value inside a list or a set of pairs of which nothing says the type: a number is a number
        try: v = soft_json(raw)
        except Exception: v = None
        if type(v) in (int, float, bool): return v
    if w in ("string", None) and len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "\"'" and raw[0] not in raw[1:-1]: raw = raw[1:-1]
    return as_doc(raw, d)
def xml_args(n, D, t, T, f, reader):                                                               # {parameter: value} of one call, or None if there is text that cannot be read
    P, many = {k: as_doc(v, D.get(k) if reader == "B" else None) for k, v in n.at.items() if n.tag in T and k != "="}, set(); kids = list(n.kids)
    while len(kids) == 1 and kids[0].tag in BOX + ("param",) and "name" not in kids[0].at and (kids[0].tag not in D or any(key_of(x) in D for x in kids[0].kids)): n = kids[0]; kids = list(n.kids)
    kids = [y for x in kids for y in (x.kids if x.tag in BOX and x.tag not in D and x.kids else [x])]
    for x in kids:
        k = key_of(x)
        if x.tag in OUT: continue
        if x.tag in ("name", "tool_name", "function_name") and k not in D or x.tag in WRAP and k not in D and x.start == x.end: continue
        v = xml_value(x, D.get(k), t, reader)
        if k in P and D.get(k, {}).get("type") == "array" and not isinstance(v, list): P[k] = (P[k] if k in many else [P[k]]) + [v]; many.add(k)      # one tag for each value of a list
        else: P[k] = v
    if kids: return P
    s = re.sub(r"^```\w*\s*|\s*```$", "", html.unescape(t[n.start:n.end]).strip()).strip()
    if not s: return P
    try:
        x = soft_json(s); C = data_calls(x, T); x = x[0] if isinstance(x, list) and len(x) == 1 else x
        if C: return C[0][1] if len(C) == 1 and C[0][0] == f else None                     # several calls in one tag: left to the reader of data
        if isinstance(x, dict): return x
    except Exception: pass
    if s.startswith("("): e = scan(s, 0); s = s[:e] if e else s
    while s[:1] in ("(", "[") and scan(s, 0) == len(s): s = s[1:-1].strip()                 # <tool>[a="x", b=1]</tool>
    if soft_python(s, T): return None                                                      # <tool>[tool(a=1)]</tool>: left to the Python reader
    C = soft_python(f + "(" + s + ")", T) if re.match(r"[\"']?\w+[\"']?\s*=", s) else []; return C[0][1] if len(C) == 1 and C[0][1] else None
def soft_xml(t, T, reader="B"):
    out = []
    def walk(n):
        f = name_of(n, T)
        if not f and n.tag in FUNC: f = next((x for x in (t[k.start:k.end].strip() for k in n.kids if k.tag in ("name", "tool_name", "function_name")) if x in T), None)
        if not f:
            had = len(out)
            for k in n.kids: walk(k)
            f = (n.at.get("name") or n.at.get("=") or next((t[k.start:k.end].strip() for k in n.kids if k.tag in ("name", "tool_name", "function_name")), None)) if n.tag in FUNC else n.tag if n.kids and n.tag not in PAR + BOX + OUT + WRAP and all(k.tag in PAR and "name" in k.at for k in n.kids) else None
            if f and len(out) == had and any(k.tag in PAR + BOX for k in n.kids): out.append((f, {"": None}))      # a tool that is not offered
            return
        P = xml_args(n, T[f], t, T, f, reader)
        if P is not None: out.append((f, P))
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    if T and "<" in t: walk(tree(t, T))
    return out if offered(out, T) else []
def scan(t, i, mend=False):                                                                # end of the bracket that opens at i, strings respected. mend: put in closing brackets that are missing; gives the text
    pair = {"(": ")", "[": "]", "{": "}"}; st, q, j, o = [], None, i, []
    while j < len(t):
        c = t[j]
        if q:
            o.append(c)
            if c == "\\" and j + 1 < len(t): o.append(t[j + 1]); j += 1
            elif c == q: q = None
        else:
            if c == '"' or c == "'" and st and not (t[j - 1].isalnum() and t[j + 1:j + 2].isalnum()): q = c
            elif c in pair: st.append(pair[c])
            elif c in ")]}":
                if mend:
                    while st and st[-1] != c and c in st: o.append(st.pop())
                if not st or st[-1] != c: return None
                st.pop()
            o.append(c)
            if not st: return "".join(o) if mend else j + 1
        j += 1
    return "".join(o) + "".join(reversed(st)) if mend and not q and st else None
def quotes(t, marks="\""):                                                                  # a quotation mark inside a value ("the "a" of b"): one that is not followed by , : = or a closing bracket cannot be the end of the value and is taken as part of it
    t = re.sub(r"(?<=[:=,\[({\s])([\"'])\1(\w[^\"'\n]*)\1\1(?=\s*[,:\]})])", r"\1\2\1", t); o, q, j = [], None, 0      # ""x""
    while j < len(t):
        c = t[j]
        if q and c == "\\" and j + 1 < len(t): o.append(t[j:j + 2]); j += 2; continue
        if q and c == q:
            if re.compile(r"\s*(?:[,:\]})=]|$)").match(t, j + 1): q = None
            else: o.append("\\")
        elif not q and c in marks and re.search(r"(?:^|[\[{(,:=])\s*$", t[max(0, j - 200):j]): q = c
        o.append(c); j += 1
    return "".join(o)
class Words(ast.NodeTransformer):                                                          # true, false and null inside a Python call
    def visit_Name(self, n): return ast.copy_location(ast.Constant({"true": True, "false": False, "null": None}[n.id]), n) if n.id in ("true", "false", "null") else n
def soft_python(t, T):
    out = []; i = 0; N = "|".join(sorted(map(re.escape, T), key=len, reverse=True))
    if not N: return []
    rx = re.compile(r"(?<![\w.])(" + N + r")[\"']?\s*>?\s*\(")
    while True:
        m = rx.search(t, i)
        if not m: return out
        i = m.end(); e = scan(t, m.end() - 1); s = t[m.end() - 1:e] if e else scan(t, m.end() - 1, True)
        if not s:
            u = quotes(t[m.end() - 1:], "\"'"); e = scan(u, 0); s = u[:e] if e else None; e = None
            if not s: continue
        i = e or i
        for a in (s, quotes(s, "\"'"), re.sub(r"\s*\n\s*", " ", s), re.sub(r"\s*/?>\s*\)$", ")", s), re.sub(r"([(,]\s*)[\"'](\w+)[\"']\s*=(?!=)", r"\1\2=", s)):
            try:
                b = Words().visit(ast.parse(m[1] + a, mode="eval")).body; D = list(T[m[1]])
                if not isinstance(b, ast.Call) or len(b.args) > len(D) or any(isinstance(x, ast.Starred) or isinstance(x, ast.Name) and x.id in D for x in b.args): continue
                P = {k: value(x) for k, x in zip(D, b.args)}; P.update({k.arg: value(k.value) for k in b.keywords}); out.append((m[1], P)); break      # values without a name go by the order in the description
            except Exception: continue
def other_python(t, T):                                                                    # f(a=1) at the start of a line or after a bracket or comma, f not offered
    out = []; i = 0; rx = re.compile(r"(?:^|[\[,;(\n])\s*([A-Za-z_][\w.]*)\s*\((?=(\s*[A-Za-z_]\w*\s*=(?!=))?)")
    while True:
        m = rx.search(t, i)
        if not m: return out
        e = scan(t, m.end() - 1); i = e if e and (m[1] in T or m[2]) else m.end()
        if e and m[2] and m[1] not in T: out.append((m[1], {"": t[m.end() - 1:e]}))
def soft_blobs(t, T):                                                                      # data anywhere in the text; missing brackets are put in only if nothing else can be read, stray quotation marks if that gives more calls
    a, u = blobs_in(t, T), quotes(t) if "{" in t else t; b = blobs_in(u, T) if u != t else []
    return b if offered(b, T) > offered(a, T) else a
def blobs_in(t, T):
    for mend in (False, True):
        out = []; i = 0
        while i < len(t):
            if t[i] in "[{":
                e = None if mend else scan(t, i); s = scan(t, i, True) if mend else t[i:e] if e else None
                if s:
                    try: C = data_calls(soft_json(s), T)
                    except Exception: C = []
                    if C and (not mend or offered(C, T)):
                        if mend: return out + C
                        out += C; i = e; continue
            i += 1
        if offered(out, T): return out
    return []
def offered(C, T): return sum(n in T for n, _ in C)
def soft_loose(t, T):                                                                      # <tool a="x", b=["y"])  and  <tool|{"a": "x"}>  : name, then pairs or data, whatever closes it
    out = []; N = "|".join(sorted(map(re.escape, T), key=len, reverse=True))
    if not N: return []
    for m in re.finditer(r"[<\[(](" + N + r")\s*([|\s])\s*", t):
        i, D, P = m.end(), T[m[1]], {}
        if t[i:i + 1] == "{":
            e = scan(t, i)
            try: P = soft_json(t[i:e]) if e else {}
            except Exception: P = {}
        else:
            while True:
                k = re.compile(r"[\s,]*[\"']?([A-Za-z_]\w*)[\"']?\s*=\s*").match(t, i)
                if not k: break
                i = k.end(); q = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|[^\s,()<>\[\]{}\"']+").match(t, i); e = scan(t, i) if t[i:i + 1] in ("[", "{") else q.end() if q else None
                if not e: P = {}; break
                try: P[k[1]] = soft_json(t[i:e])
                except Exception: P[k[1]] = t[i:e]
                i = e
        if isinstance(P, dict) and P: out.append((m[1], P))
    return out
def lenient(reply, tools, reader="B"):
    if isinstance(reply, (list, dict)): reply = json.dumps(reply)
    if not isinstance(reply, str) or not reply.strip(): return []
    t = re.sub(r"<think(ing)?>.*?</think\1>", " ", reply, flags=re.S); t = re.split(r"<think(?:ing)?>", re.split(r"</think(?:ing)?>", t)[-1])[0].replace("\\_", "_"); T = props(tools)      # thinking that never ends is no reply
    inner = re.findall(r"<TOOLCALL>(.*?)(?:</TOOLCALL>|$)", t, re.S)
    for part in (["\n".join(inner)] if inner else []) + [t]:                               # inside the tag first, then the whole reply
        for f in (soft_xml, soft_blobs, soft_python, soft_loose):
            try: C = f(part, T, reader) if f is soft_xml else f(part, T)
            except RecursionError: C = []                                                  # thousands of brackets in each other
            if C:
                if f is soft_python: C = C + other_python(part, T)
                out = []                                                                   # the same call written twice counts once
                for c in C:
                    if c not in out and (c[1] or f is soft_blobs or not any(n == c[0] and P for n, P in C)): out.append(c)      # f() in the text beside f(a=1) is the name of the tool and no call; so is <f><function name="f">...
                return out
    return []

# ---- the maintainers' rules for right and wrong, Python entries
TYPE = {"string": str, "integer": int, "float": float, "boolean": bool, "array": list, "tuple": list, "dict": dict, "any": str}
std = lambda s: re.sub(r"[ \,\.\/\-\_\*\^]", "", s).lower().replace("'", '"') if type(s) == str else s
def type_of(ok): return next((type(a) for a in ok if a != ""), None)
def type_ok(v, ok, want, inner):                                                           # (types fit, value is the name of a variable)
    t = type_of(ok); var = t is not None and t != want
    if type(v) == want:
        if inner is None: return True, var
        for a in ok:
            if all(type_ok(x, a, inner, None)[0] for x in v) if type(a) == list else True: return True, var
        return False, var                                                                  # inner types do not fit
    return (True, True) if t is not None and type(v) == t else (False, False)
def dict_ok(v, ok):
    for a in ok:
        if a == "": continue
        if all(k in a and std(x) in [std(y) for y in a[k]] for k, x in v.items()) and all(k in v or "" in y for k, y in a.items()): return True
    return False
def one_ok(c, f, answer):
    (n, P), ok = c, list(answer.values())[0]; D, need = f["parameters"]["properties"], f["parameters"]["required"]
    if n != f["name"] or any(p not in P for p in need): return False
    for p, v in P.items():
        if p not in D or p not in ok: return False
        t = D[p]["type"]; want = TYPE[t]; inner = TYPE[D[p]["items"]["type"]] if t in ("array", "tuple") else None
        if t == "tuple" and type(v) == tuple: v = list(v)
        if t == "float" and type(v) == int: v = float(v)
        fit, var = type_ok(v, ok[p], want, inner)
        if not fit: return False
        if not var:
            if want == dict:
                if not dict_ok(v, ok[p]): return False
                continue
            if want == list and inner == dict:
                if not any(len(v) == len(a) and all(dict_ok(x, [y]) for x, y in zip(v, a)) for a in ok[p]): return False
                continue
            if want == str:
                if std(v) not in [std(a) for a in ok[p] if type(a) == str]: return False
                continue
            if want == list:
                if [std(x) for x in v] not in [[std(x) for x in a] for a in ok[p]]: return False
                continue
        if v not in ok[p]: return False
    return all(p in P or "" in ok[p] for p in ok)
def grade(calls, entry, answers, kind):                                                    # entry = the tools offered, answers = accepted calls, kind = part of the leaderboard the question comes from
    try:
        if calls is None or len(calls) != len(answers): return False
        find = lambda n: next((f for f in entry if f["name"] == n), None)
        if "parallel" in kind:                                                             # any order; accepted calls are ticked off one by one
            left = list(calls)
            for a in answers:
                hit = next((i for i, c in enumerate(left) if one_ok(c, find(list(a)[0]), a)), None)
                if hit is None: return False
                left.pop(hit)
            return True
        return one_ok(calls[0], find(list(answers[0])[0]) if "multiple" in kind else entry[0], answers[0])
    except Exception: return False
