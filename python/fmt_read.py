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
    if t in ("array", "tuple"): return (list(v) if t == "array" else v) if isinstance(v, (list, tuple)) else raw      # 1, 2, 3 without brackets is a list too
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
    tag, at, i = m[1], {}, m.end(); bare = re.compile(r"\s+([^<>=\"']+?)(?=\s+type\s*=|\s*/?>)|\s*\"([^<>\"]*)\"(?=\s+type\s*=|\s*/?>)|\s*(\[[^<>]*\]|\{[^<>]*\})(?=\s+type\s*=|\s*/?>)").match(t, i) if tag not in OUT + BOX or t[m.end():m.end() + 1] in "\"'" else None      # <a 7 type="integer"/>, <a some words>, <b "x"/>, <b"x">, <c ["x"]>
    if bare: at["="], i = bare[1] or bare[2] or bare[3] or "", bare.end()
    end, pair = re.compile(r"\s*,?\s*(?:(/?)>|(?=</))"), re.compile(r"\s*,?\s*([A-Za-z_][\w.:-]*)?\s*=\s*")
    while True:
        e = end.match(t, i) or "=" in at and re.compile(r"\s*(\])+\s*(?:>|(?=</|$))").match(t, i)      # <a="x", b="y"]
        if e and tag in BOX and at.get("name") and "value" in at: tag = "param"             # <params name="a" value="x"/>
        if e: return tag, at, e.end(), e[1] == "/" or ("=" in at and tag not in FUNC + PAR)
        k = pair.match(t, i)
        if not k or not k[1] and at: return None
        i = k.end(); c = t[i:i + 1]
        if c and c in "\"'":
            q = re.compile(re.escape(c) + r"(?=\s*,?\s*(?:[\])]+\s*)?(?:/?>|</)|\s*[\])]+\s*$|\s*,?\s+[A-Za-z_][\w.:-]*\s*=)").search(t, i + 1)
            if not q: return None
            v, i = t[i + 1:q.start()], q.end()
            if k[1] == "name" and v[-1:] == c and re.fullmatch(r"[\w.:-]+", v[:-1]): v = v[:-1]      # name="tool""
        elif c and c in "[{":
            e = scan(t, i)
            if not e: return None
            v, i = t[i:e], e + bool(re.match(r"[\"'](?=\s|/?>)", t[e:e + 2]))               # value={"a": 1}" type="dict"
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
            if k is None and c[1] in PAR and st[-1].tag in PAR: k = len(st) - 1             # <param name="a">x</parameter>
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
    if "value" not in n.at and not n.kids:
        while True:                                                                        # closing tags that belong to nothing in the value, and "> left over from a pair: <a>16:30">
            m = re.search(r"\s*</([\w.:-]+)\s*>$", raw)
            if not m or "<" + m[1] in raw: break
            raw = raw[:m.start()]
        m = re.fullmatch(r"\"?([^\"<>]*)\"\s*/?>", raw); raw = m[1] if m else raw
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
        if "=" in x.at and x.tag in D: P.update({a: as_doc(w, D.get(a) if reader == "B" else None) for a, w in x.at.items() if a not in P and a != "=" and (a in D and not (a == "type" and word(w)) or a not in ("type", "name", "value"))})      # <a="x", b="y" c=5>: several pairs in one tag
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
    t = re.sub(r"<!--.*?-->", "", re.sub(r"<!\[CDATA\[(.*?)\]\]>", lambda m: html.escape(m[1], quote=False), t, flags=re.S), flags=re.S)
    t = re.sub(r"</(param|parameter)\s+(?=name\s*=)", r"</\1><\1 ", t)                      # </param name="b">2</param>
    t = re.sub(r"(<(?:param|parameter)\s+name\s*=\s*\"[^\"<>]*\")\s*>([^<>\"]*)\"(?:\s+value\s*=\s*\"\2\")?(\s+type\s*=\s*\"[^\"<>]*\")\s*/>", r'\1 value="\2"\3/>', t)      # <param name="a">x" type="string"/>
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
        else:
            try: x = [value(y) for y in ast.parse("f" + s, mode="eval").body.args]
            except Exception: x = []
            P = dict(zip(x[::2], x[1::2])) if x and len(x) % 2 == 0 and all(isinstance(y, str) and y in T[m[1]] for y in x[::2]) else bare_pairs(s, T[m[1]])      # f("a", 1, "b", 2)

            if P: out.append((m[1], P))
def bare(v):                                                                               # a value outside quotation marks: data if it is data, else the text as it stands
    try: x = value(Words().visit(ast.parse(v.strip(), mode="eval")).body); return v.strip() if isinstance(x, tuple) and v.strip()[0] != "(" and any(isinstance(y, str) for y in x) and not re.search(r"[\"']", v) else x      # Boston, MA is one text
    except Exception: return None if not v.strip() or re.search(r"[\"'`<>\[\]{}\n]", v) else v.strip()
def bare_pairs(s, D):                                                                      # (a=some words, b=x@y.com:z, c=1), or None if anything is left over
    s = s.strip()[1:-1]; P, i = {}, 0
    while i < len(s):
        k = re.compile(r"\s*,?\s*([A-Za-z_]\w*)\s*=(?!=)\s*").match(s, i)
        if not k: return None if s[i:].strip(" ,\n") else P
        i = k.end(); q = re.compile(r",\s*[A-Za-z_]\w*\s*=(?!=)|$"); e = i
        while True:                                                                        # up to the next name, but not inside brackets or quotation marks
            e = q.search(s, e).start(); v = s[i:e]
            if e == len(s) or bare(v) is not None or v.strip() in ("None", "null"): break
            e += 1
        x = bare(v)
        if x is None and v.strip() not in ("None", "null") or k[1] not in D: return None
        P[k[1]] = x; i = e
    return P
def other_python(t, T):                                                                    # f(a=1) at the start of a line or after a bracket or comma, f not offered
    out = []; i = 0; rx = re.compile(r"(?:^|[\[,;(\n])\s*([A-Za-z_][\w.]*)\s*\((?=(\s*[A-Za-z_]\w*\s*=(?!=))?)")
    while True:
        m = rx.search(t, i)
        if not m: return out
        e = scan(t, m.end() - 1); i = e if e and (m[1] in T or m[2]) else m.end()
        if e and m[2] and m[1] not in T: out.append((m[1], {"": t[m.end() - 1:e]}))
def soft_blobs(t, T):                                                                      # data anywhere in the text; missing brackets are put in only if nothing else can be read, stray quotation marks if that gives more calls
    N = "|".join(sorted(map(re.escape, T), key=len, reverse=True))
    if N and "{" in t: t = re.sub(r"(?<=[{,\s:])([\"'])(\w+)(?!\1)[\"'](?=\s*:)", r'"\2"', re.sub(r"(?<=[{,:])([\"'])(\w+)(?!\1)[\"'](?=\s*:)", r'"\2"', t)); t = re.sub(r'([\"\'])(' + N + r')\1\s*:\s*(?=[\"\']\w+[\"\']\s*:)', r'"\2":{', t); t = re.sub(r'\"(function|name)\"\s*:?\s*(' + N + r')\"', r'"\1":"\2"', t)      # "a': 1  "tool":"a": 1  "function"tool"
    L = re.split(r"\s*</TOOLCALL>\s*<TOOLCALL>\s*|\x00", t)
    if len(L) > 1:                                                                         # each block by itself, if that gives more calls
        a, b = soft_blobs(" ".join(L), T), [c for x in L for c in soft_blobs(x, T)]; return b if offered(b, T) > offered(a, T) else a
    a, u = blobs_in(t, T), quotes(t) if "{" in t else t; b = blobs_in(u, T) if u != t else []
    return b if offered(b, T) > offered(a, T) else a
def blobs_in(t, T):
    best = []
    for mend in (False, True):
        out = []; i = 0
        if mend and best and len(re.findall(r"[\"'](?:" + "|".join(map(re.escape, T)) + r")[\"']", t)) <= offered(best, T): return best      # every name that is written as data has been read
        while i < len(t):
            if t[i] in "[{":
                e = None if mend else scan(t, i); s = scan(t, i, True) if mend else t[i:e] if e else None
                if s:
                    try: C = data_calls(soft_json(s), T)
                    except Exception: C = []
                    if C and (not mend or offered(C, T)):
                        out += C
                        if mend: break
                        i = e; continue
            i += 1
        if offered(out, T) > offered(best, T): best = out
    return best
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
USUAL = "param params parameter parameters argument arguments args kwargs function functions TOOLCALL json xml python".split()
def fill(D): return re.compile(r"(?:[\s,;:=|(\[{<>\])}\"'`/]|\b(?:" + "|".join(w for w in USUAL if w not in D) + r")\b)*")      # what may stand between a tool and its parameters: brackets, marks and the usual words
def whole(C, tools):                                                                       # every call is to an offered tool, holds what it needs and nothing unknown, and no value has swallowed the next one
    F = {f["name"]: f["parameters"] for f in tools}
    return bool(C) and all(n in F and isinstance(P, dict) and all(k in P for k in F[n]["required"]) and all(k in F[n]["properties"] for k in P) and not any(isinstance(v, str) and re.search(r"(?<!\w)" + re.escape(k) + r"[\"']?\s*(?:=|:|>)\s*[\"'\[{\d]", v) for a, v in P.items() for k in F[n]["properties"] if k != a) and not any(isinstance(v, str) and re.search(r"[\"']\s*,?\s+\w+\s*=\s*[\"']", v) or isinstance(v, dict) and v and F[n]["properties"][a].get("type") != "dict" and all(k in F[n]["properties"] for k in v) for a, v in P.items()) for n, P in C)
NOT = r"(?!(?:" + "|".join(USUAL + list(KEY_N) + [r"func\w*", "type", "id", "required", "properties", "description"]) + r")\b)"
LEFT = re.compile(r"(?<![\w.'])" + NOT + r"[A-Za-z_][\w.]*[\"'`]?\s*[,:]?\s*(?:[\"']?(?:params?|parameters?|arguments?|args|kwargs|input)[\"']?\s*[:=]\s*)?[({\[<]+\s*[\"']?[A-Za-z_]\w*[\"']?\s*[:=]|<" + NOT + r"[A-Za-z_][\w.]*\s*/?>\s*<(?!/)|(?:^|[)\]}\"',]\s*)[({\[]\s*[\"']?" + NOT + r"[A-Za-z_]\w*[\"']?\s*[:=]")      # what looks like one more call or set of values
VALUE = re.compile(r"[\s}\]]*,\s*(?:[\"'][^\"'\n]*[\"']|-?\d[\d.]*|True|False|true|false|None|null)\s*(?=[,)\]])")      # f({...}, 3): a value behind the data
MORE = re.compile(r"[\s}\]]*,\s*[\"']?" + NOT + r"[A-Za-z_]\w*[\"']?\s*(?::|=(?!=))")      # ["tool", {...}, "zip": 9]: a name behind the data
def by_name(t, T, reader):                                                                 # the second look: the name of a tool, then its parameters by name, with nothing but brackets, marks and the usual words between them
    N = "|".join(sorted(map(re.escape, T), key=len, reverse=True)); out = []
    if not N: return []
    M = list(re.finditer(r"(?<![\w.])(" + N + r")(?![\w.]|-\w)", t))
    if M and LEFT.search(t[:M[0].start()]): return []
    for j, m in enumerate(M):
        s = t[m.end():M[j + 1].start() if j + 1 < len(M) else len(t)]; D = T[m[1]]; P = None; z = None; i = fill(D).match(s).end(); a = re.compile(r"\s*(?:</\w+>)?\s*:?\s*(?:```\w*)?\s*").match(s).end()
        if any(w not in D for w in re.findall(r"[(,]\s*(params?|parameters?|arguments?|args|kwargs)\s*=", s)) and s.lstrip()[:1] == "(": return []      # f(params={...}): params is a name that the tool does not have
        if s[a:a + 1] in ("{", "["):                                                       # name, then the data
            e = scan(s, a)
            try: x = soft_json(s[a:e]) if e else None
            except Exception: x = None
            if isinstance(x, dict): x = next((x[q] for q in KEY_P if q not in D and isinstance(x.get(q), dict)), x); P = x if x and all(k in D for k in x) else None; z = e if P else None
            elif isinstance(x, list) and x and D and next(iter(D.values())).get("type") in ("array", "tuple") and not any(isinstance(y, dict) for y in x): P = {next(iter(D)): x}; z = e
        if P is None and re.match(r"<(?:params?|parameters?|arg|argument)\b", s[a:]):
            C = soft_xml('<function name="' + m[1] + '">' + s[a:] + "</function>", T, reader); P = C[0][1] if len(C) == 1 else None
        if P is None: P = pairs(s, i, D, reader, t[max(0, m.start() - 1):m.start()] == "<"); P, z = P if isinstance(P, tuple) else (P, None)
        if P is None:
            u = re.match(r">\s*([^<>\n]+?)\s*</" + re.escape(m[1]) + r"\s*>", t[m.end():])          # <tool>value</tool>
            if u and t[max(0, m.start() - 1):m.start()] == "<" and D: P = {next(iter(D)): as_doc(html.unescape(u[1]), next(iter(D.values())) if reader == "B" else None)}
        if P is False: return []                                                           # named values that cannot be read, or one that the tool does not have: no second look at this reply
        if P is None and D and re.match(r"[\"']\s*[,:]\s*[\[{(]", s): return []      # "tool", [data that cannot be read]
        if P and z is not None and (LEFT.search(s, z) or VALUE.match(s, z) and s[:z].lstrip()[:1] == "(" or MORE.match(s, z)): return []      # more data than has been read: a call to a tool that is not offered, a second set of values, a value without a name
        if P and j + 1 < len(M) and t[max(0, m.start() - 2):m.start()] == t[max(0, M[j + 1].start() - 2):M[j + 1].start()] == "</" and M[j + 1][1] != m[1] and all(a in T[M[j + 1][1]] for x in (P if isinstance(P, list) else [P]) for a in x): return []      # </one>values</other>, and the values fit both: whose they are is not plain
        if P: out += [(m[1], x) for x in (P if isinstance(P, list) else [P])]
        elif not D and t[max(0, m.start() - 1):m.start()] == "<" and re.match(r"\s*/?>", s): out.append((m[1], {}))      # <tool> of a tool without parameters
    return [c for c in out if c[1] or not any(n == c[0] and P for n, P in out)] + other_python(t, T)
def pairs(s, i, D, reader, xml):
    K = "|".join(sorted(map(re.escape, D), key=len, reverse=True)); P = {}
    if not K: return None
    had = []
    z = i; key = re.compile(r"(<?)[\"']?(?<!\w)(" + K + r")(?!\w)[\"']?\s*(?:=|:|>)\s*"); i = max(0, i - 2) if not key.match(s, i) and key.match(s, max(0, i - 2)) else i
    while True:
        k = key.match(s, i) or key.match(s, max(0, i - 1)) or key.match(s, max(0, i - 2))
        if not k: return False if P and re.match(r"[\s,;>|]*<?[\"']?(?!(?:params?|parameters?|arguments?|args|kwargs|functions?|TOOLCALL)\b)[A-Za-z_][\w.-]*[\"']?\s*(?:=|(?<=\w)>\s*[^\s<]|:\s*[\"'\[{\d])", s[z:]) else (had + [P], z) if P else None      # a parameter that the tool does not have: no second look. Other text behind the last value is no part of the call
        if k[2] in P:                                                                      # the same names again: the next call
            if k[2] != next(iter(P)) or not (xml or k[1] or re.search(r"[)\]}]", s[z:k.start(2)])): return False      # but not within the same brackets
            had.append(P); P = {}
        xml = xml or bool(k[1]); i = k.end(); c = s[i:i + 1]
        if k[2] == "type" and word(s[i:i + 12].strip("\"' ")): return False                # type="dict" may be a label and no value
        if c and c in "\"'":
            q = re.compile(re.escape(c) + r"(?=\s*(?:[,\])}>;<\n]|/>|$)|\s+<?[\"']?(?:" + K + r")[\"']?\s*[=:>]|\s+[A-Za-z_]\w*\s*=\s*[\"'\[{\w])").search(s, i + 1)
            if not q: return False
            v, i = s[i + 1:q.start()], q.end(); P[k[2]] = as_doc(html.unescape(v), D[k[2]] if reader == "B" else None) if xml else re.sub(r"\\([\"'])", r"\1", v)
        elif c and c in "[{":
            e = scan(s, i); v = s[i:e] if e else ""
            try: x = soft_json(v)
            except Exception: return False
            P[k[2]] = as_doc(v, D[k[2]] if reader == "B" else None) if xml else x; i = e
        else:
            q = re.compile(r",\s*<?[\"']?(?:" + K + r")[\"']?\s*[=:>]|[\])}<>\n]|$").search(s, i); v = s[i:q.start()].strip(" ,"); i = q.start()
            if not v or re.search(r"[\"'`]", v): return False
            P[k[2]] = as_doc(html.unescape(v), D[k[2]] if reader == "B" else None) if xml else bare(v)
        w = re.compile(r"\s*,?\s*type\s*=\s*[\"']?([\w\[\]]+)[\"']?|(?:[\s/>]*</(?:" + K + r")\s*>(?=\s*(?:<|$)))+|\s*</" + re.escape(k[2]) + r"\s*>").match(s, i) if "type" not in D or "</" in s[i:i + 4] else None      # </a>, and a type written behind the value
        if w and w[1] and word(w[1]) and xml: P[k[2]] = as_doc(html.unescape(v), {"type": word(w[1])} if word(w[1]) != D[k[2]].get("type") else D[k[2]])      # a type written behind the value counts, for both readers
        i = w.end() if w else i; z = i; i = fill(D).match(s, i).end()
def lenient(reply, tools, reader="B"):
    if isinstance(reply, (list, dict)): reply = json.dumps(reply)
    if not isinstance(reply, str) or not reply.strip(): return []
    t = re.sub(r"<think(ing)?>.*?</think\1>", " ", reply, flags=re.S); t = re.split(r"<think(?:ing)?>", re.split(r"</think(?:ing)?>", t)[-1])[0].replace("\\_", "_"); T = props(tools)      # thinking that never ends is no reply
    C = first_look(t, T, reader)
    L = []; [L.append(c) for c in by_name(t, T, reader) if c not in L]
    part = lambda c, C: any(c[0] == n and c[1] != P and isinstance(P, dict) and all(a in P and P[a] == v for a, v in c[1].items()) for n, P in C)
    if len(C) > 1 and t.count("{") > t.count("}") and part(C[-1], C[:-1]): C = C[:-1]       # the same call again, cut off by the end of the reply
    if whole(C, tools): L = [c for c in L if c in C or not part(c, C)]                     # a part of a call that has been read is no new call
    if whole(C, tools) and not (len(L) > len(C) and all(c in L for c in C)): return C      # the second look may also add calls to those already read
    return L if whole(L, tools) and len(L) >= len(C) else C                                # the second look counts only if it gives whole calls, and no fewer than the first
def first_look(t, T, reader):
    inner = re.findall(r"<TOOLCALL>(.*?)(?:</TOOLCALL>|$)", t, re.S)
    for part in (["\n".join(inner)] if inner else []) + [t]:                               # inside the tag first, then the whole reply
        for f in (soft_xml, soft_blobs, soft_python, soft_loose):
            try: C = f(part, T, reader) if f is soft_xml else f("\x00".join(inner) if f is soft_blobs and part is not t and len(inner) > 1 else part, T)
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
