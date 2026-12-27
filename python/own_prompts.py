"""Prompts, readers and graders of our own runs, rebuilt from the official code of each benchmark. Sources and commits: notes/design_v6.md, section 6d.

  BIRD, old set-up      AlibabaResearch/DAMO-ConvAI faf7546 (MIT), bird/llm/src/gpt_request.py: tables as code, question as a comment (with knowledge, step by step)
  BIRD, new set-up      snowflakedb/ArcticTraining ac49f99 (Apache 2.0), projects/arctic_text2sql_r1: process_dataset.py (tables with example values) and infer.py (messages)
  AGIEval, old set-up   ruixiangcui/AGIEval 84ab72d (MIT), src/dataset_loader.py zero-shot, openai_api.py (chat messages) and src/post_process.py
  AGIEval, new set-up   open-compass/opencompass 359f6bf (Apache 2.0), agieval_gen_5c79b4.py and utils/text_postprocessors.py
Differences from the official code, all forced by asking chat models through one interface:
  - BIRD old: written for completion models that continue after "SELECT". A chat model gets the same text; if its reply has a code block the last one is read, else the text
    from the first SELECT or WITH, else SELECT is put in front as in the original. The stop strings are dropped, so the official reader stops at the first semicolon.
    Our own reader (read_sql) takes the last query of the reply, with both prompts.
  - BIRD new: the words "Let me solve this step by step. <think>" that the original writes into the model's mouth are left out. Values that match the question are found with
    SQLite's full-text search (BM25, Porter stemming) in place of Lucene; the filter after it is the original one. Compared with an imitation of Lucene's published rules, not
    with Lucene itself: the prompt is the same text for 1,783 of 1,946 questions, and of 1,672 values that the gold queries need ours finds 1,528, the imitation 1,525.
  - Grading: 'now' is one fixed moment (fix_now).
  - Everywhere: temperature 0 and one try, the same token limit in every arm of a model.
Model-written SQL runs read-only, in its own process, with a time limit.
"""
import functools, json, os, re, sqlite3, time, unicodedata
from collections import OrderedDict
import numpy as np

DB = "data/ext/own/bird_db/dbs/dev_databases"
TABLES = "data/ext/own/bird_db/dev_20240627/dev_tables.json"
FTS = "data/derived/own/fts"
STOP = set("a an and are as at be but by for if in into is it no not of on or such that the their then there these they this to was will with".split())      # Lucene's English list


def path(db):
    return f"{DB}/{db}/{db}.sqlite"


def connect(db, decode=False):
    c = sqlite3.connect(f"file:{path(db)}?mode=ro&immutable=1", uri=True, check_same_thread=False)
    if decode:
        c.text_factory = lambda b: b.decode(errors="ignore")
    return c


# --- BIRD, old set-up --------------------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def ddl(db):
    c = connect(db)
    return "\n\n".join(r[0] for r in c.execute("SELECT sql FROM sqlite_master WHERE type='table'"))            # sqlite_sequence stays in, as in the original


def bird_old(q):
    return [{"role": "user", "content": ddl(q["db_id"]) + "\n\n" + f"-- External Knowledge: {q['evidence']}\n-- Using valid SQLite and understading External Knowledge, answer the following questions for the tables provided above.\n"
             f"-- {q['question']}" + "\nGenerate the SQL after thinking step by step: " + "\nSELECT "}]


def read_bird_old(t):
    t = t or ""
    b = re.findall(r"```(?:\w+)?\s*\n?(.*?)```", t, re.S)
    b = [x for x in b if re.search(r"\b(SELECT|WITH)\b", x, re.I)]
    if b:
        s = b[-1]
    else:
        m = re.search(r"(?im)^\W*((?:SELECT|WITH)\b.*)", t, re.S) or re.search(r"(\bSELECT\b.*)", t, re.S)
        s = m.group(1) if m else "SELECT " + t
    return s.split(";")[0].strip()


# --- BIRD, new set-up --------------------------------------------------------------------------------------------------------------------------------
RESERVED = set("""IDENTIFIED FOREIGN CONSTRAINT USER POSITION DESCRIBE CHECK RECURSIVE REAL CONTINUE GLOBAL RLIKE INSENSITIVE BOOLEAN CHAR ROLE CASE SCHEMA CLOB RESIGNAL ROW DEC TOP EXCEPT SENSITIVE OUT RENAME READS
BLOB INT EXTERNAL LOCALTIMESTAMP DECLARE DO AS OVER CONDITION SELECT SAVEPOINT WITHIN ELSEIF UNLOCK DATABASE TRIGGER ACCESS FALSE BREAK ITERATE SMALLINT ASC YEAR DELETE ROLLBACK ON ESCAPE CREATE MONTH SPECIFIC SESSION
SQLSTATE HOLD SET EXPLAIN RETURN ROWNUM BINARY SYSDATE SQLWARNING EXTEND CAST FOR TERMINATED VIEW TRAILING HOUR VARYING RESTRICT RIGHT DISTINCT JOIN UNKNOWN VALUES TABLE OR DOUBLE DROP COMMIT PRECISION LANGUAGE START
INTERSECT IGNORE NULL CURRENT_DATE LOCK INTO NEW DESC STATIC MODIFIES GRANT VALUE LIMIT MODULE DATE LOCALTIME PERCENT REPEAT FULL USAGE ORDER WHEN PRIMARY BETWEEN CURSOR DECIMAL HAVING IF FILTER INDEX ILIKE VARCHAR EXEC
USING ROWS PLACING WHILE EXECUTE EACH LEFT FLOAT COLLATE CURRENT_TIME OPEN RANGE CROSS FUNCTION TIME BOTH NOT CONVERT NCHAR KEY DEFAULT LIKE ANALYZE EXISTS IN BIT INOUT SUM NUMERIC AFTER LEAVE INSERT TO COUNT THEN
BEFORE OUTER COLUMN ONLY END PROCEDURE OFFSET ADD INNER RELEASE FROM DAY NO CALL BY LOCAL ZONE TRUE EXIT LEADING INTEGER MERGE OLD AVG MIN SQL LOOP SIGNAL REFERENCES MINUTE UNIQUE GENERATED ALL MATCH CASCADE UNION COMMENT
FETCH UNDO UPDATE WHERE ELSE PARTITION BIGINT CHARACTER CURRENT_TIMESTAMP ALTER INTERVAL REVOKE CONNECT WITH TIMESTAMP GROUP BEGIN CURRENT REGEXP NATURAL SOME SQLEXCEPTION MAX SUBSTRING OF AND REPLACE IS""".split())
name = lambda x: f"`{x}`" if x.upper() in RESERVED or re.search(r"[^a-zA-Z0-9_]", x) else x


@functools.lru_cache(None)
def info():
    return {d["db_id"]: d for d in json.load(open(TABLES, encoding="utf-8"))}


@functools.lru_cache(None)
def sampled(db, limit=2):
    """Two different values of every column, cut at 40 characters. Kept on disk, because the large databases are slow."""
    f = f"data/derived/own/values_{db}.json"
    if os.path.exists(f):
        return json.load(open(f, encoding="utf-8"))
    c, out = connect(db), {}
    for t in info()[db]["table_names_original"]:
        for col in [r[1] for r in c.execute(f"PRAGMA table_info(`{t}`)")]:
            v = [r[0] for r in c.execute(f"SELECT `{col}` FROM (SELECT DISTINCT `{col}` FROM `{t}` WHERE `{col}` IS NOT NULL and `{col}` != '') AS unique_values LIMIT {limit}")]
            v = [x[:40] if isinstance(x, str) else x for x in v]
            if v:
                out[f"{t}.{col}".lower()] = v
    json.dump(out, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    return out


def number(s):
    try:
        float(s); return True
    except ValueError:
        return False


def build_index(db):
    """Every different text value of at most 40 characters that is not a number, one row per column and value."""
    os.makedirs(FTS, exist_ok=True); f = f"{FTS}/{db}.sqlite"
    if os.path.exists(f):
        return 0
    c, o = connect(db, True), sqlite3.connect(f + ".part"); o.execute("CREATE VIRTUAL TABLE v USING fts5(contents, col UNINDEXED, tokenize='porter unicode61')"); n = 0
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if t != "sqlite_sequence":
            for col in [r[1] for r in c.execute(f"PRAGMA TABLE_INFO('{t}')")]:
                v = [(r[0], f"{t}.{col}".lower()) for r in c.execute(f"SELECT DISTINCT `{col}` FROM `{t}` WHERE `{col}` IS NOT NULL") if isinstance(r[0], str) and 0 < len(r[0]) <= 40 and not number(r[0])]
                o.executemany("INSERT INTO v VALUES (?, ?)", v); n += len(v)
    o.commit(); o.execute("INSERT INTO v(v) VALUES ('optimize')"); o.commit(); o.close(); os.rename(f + ".part", f)
    return n


def common(a, b):
    """Longest piece of a that is also in b, as a share of a."""
    a, b = a.lower(), b.lower()
    for n in range(len(a), 0, -1):
        if any(a[i:i + n] in b for i in range(len(a) - n + 1)):
            return n / len(a)
    return 0.0


@functools.lru_cache(None)
def index(db):
    return sqlite3.connect(f"file:{FTS}/{db}.sqlite?mode=ro", uri=True, check_same_thread=False)


@functools.lru_cache(4000)
def postings(db, word):
    """Rows that hold the word, and its share of their BM25 score. BM25 is a sum over the words of a query, so each word is looked up once and not once per n-gram."""
    r = index(db).execute("SELECT rowid, rank FROM v WHERE v MATCH ?", (f'"{word}"',)).fetchall()
    return np.array([x[0] for x in r], dtype=np.int64), np.array([x[1] for x in r], dtype=float)


def top(db, words, n=10):
    """The ten best rows for these words, as MATCH 'a OR b OR c' ORDER BY rank LIMIT 10 gives them (equal scores: lower row first)."""
    p = [postings(db, w) for w in words]; i = np.concatenate([x[0] for x in p])
    if not len(i):
        return []
    s = np.concatenate([x[1] for x in p])
    if len(p) > 1:
        i, back = np.unique(i, return_inverse=True); s = np.bincount(back, s)
    s = np.round(s, 9)
    if len(s) > 200:
        k = s <= np.partition(s, n)[n]; i, s = i[k], s[k]
    return [int(x) for x in i[np.lexsort((i, s))][:n]]


def ngrams(question):
    """The word sets of all runs of one to eight words, then of the whole question, in order and without repeats."""
    w = re.findall(r"\w+|[^\w\s]", question); Q = OrderedDict()
    for x in [w[i:i + n] for n in range(1, 9) for i in range(len(w) - n + 1)] + [w]:
        k = frozenset(y.lower() for y in x if re.match(r"\w", y) and y.lower() not in STOP)
        if k:
            Q[k] = 1
    return [sorted(k) for k in Q]


def matched(db, question):
    H = OrderedDict((r, 1) for k in ngrams(question) for r in top(db, k))
    V = [index(db).execute("SELECT contents, col FROM v WHERE rowid = ?", (r,)).fetchone() for r in H]
    G = [(common(v, question), len(v), i, col, v) for i, (v, col) in enumerate(V)]; out = {}
    for s, _, _, col, v in sorted([g for g in G if g[0] > .85], reverse=True)[:20]:
        out.setdefault(col, []).append(v)
    return out


def schema(db, question):
    d, two, hit, out = info()[db], sampled(db), matched(db, question), []
    for ti, t in enumerate(d["table_names_original"]):
        cols, pk, fk = [], [], []
        for ci, ((tj, col), (_, note), typ) in enumerate(zip(d["column_names_original"], d["column_names"], d["column_types"])):
            if tj != ti:
                continue
            k = f"{t}.{col}".lower(); v = list(dict.fromkeys(hit.get(k, []) + two.get(k, [])))[:6]
            if col.lower() in (note.lower(), note.lower().replace(" ", "_"), note.lower().replace(" ", "")) or note.strip() == "":
                s = f"    {name(col)} {typ}," + (f" -- example: {v}" if v else "")
            else:
                s = f"    {name(col)} {typ}, -- {note}" + (f", example: {v}" if v else "")
            cols.append(s)
            pk += [col for p in d["primary_keys"] if ci == p or (isinstance(p, list) and ci in p)]
            for a, b in d["foreign_keys"]:
                if ci == a:
                    (ta, ca), (tb, cb) = d["column_names_original"][a], d["column_names_original"][b]; ta, tb = d["table_names_original"][ta], d["table_names_original"][tb]
                    fk.append(f"    CONSTRAINT fk_{ta.lower().replace(' ', '_')}_{ca.lower().replace(' ', '_')} FOREIGN KEY ({name(ca)}) REFERENCES {name(tb)} ({name(cb)}),")
        if cols:
            pk = [f"    PRIMARY KEY ({', '.join(name(x) for x in dict.fromkeys(pk))}),"] if pk else []
            s = f"CREATE TABLE {name(t)} (\n" + "\n".join(cols + pk + list(dict.fromkeys(fk)))
            out.append((s[:-1] if s.endswith(",") else s) + "\n);")
    return "\n\n".join(out)


SYSTEM = ("You are a data science expert. Below, you are provided with a database schema and a natural language question. Your task is to understand the schema and generate a valid SQL query to answer the question.")
FORMAT = """Please provide a detailed chain-of-thought reasoning process and include your thought process within `<think>` tags. Your final answer should be enclosed within `<answer>` tags.

Ensure that your SQL query follows the correct syntax and is formatted as follows:

```sql
-- Your SQL query here
```

Example format:
<think> Step-by-step reasoning, including self-reflection and corrections if necessary. [Limited by 4K tokens] </think>
<answer> Summary of the thought process leading to the final SQL query. [Limited by 1K tokens]

```sql
Correct SQL query here
```
</answer>"""


def bird_new(q):
    question = q["question"] if not (q["evidence"] or "").strip() else q["evidence"] + "\n" + q["question"]
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"""Database Engine:
SQLite

Database Schema:
{schema(q['db_id'], question)}
This schema describes the database's structure, including tables, columns, primary keys, foreign keys, and any relevant relationships or constraints.

Question:
{question}

Instructions:
- Make sure you only output the information that is asked in the question. If the question asks for a specific column, make sure to only include that column in the SELECT clause, nothing more.
- The generated query should return all of the information asked in the question without any missing or extra information.
- Before generating the final SQL query, please think through the steps of how to write the query.

Output Format:
{FORMAT}"""}]


def read_bird_new(t):
    b = re.findall(r"```sql\s*(.*?)\s*```", t or "", re.S)
    return b[-1].strip() if b else ""


def first_statement(s):
    """Up to the first semicolon that ends a statement, not one inside quotes or comments."""
    for m in re.finditer(";", s):
        if sqlite3.complete_statement(s[:m.end()]):
            return s[:m.start()].strip()
    return s.strip()


def last_query(s):
    """The last statement that is a query; without one, the first statement."""
    out, a = [], 0
    for m in re.finditer(";", s):
        if sqlite3.complete_statement(s[a:m.end()]):
            out.append(s[a:m.start()].strip()); a = m.end()
    out.append(s[a:].strip()); return next((x for x in reversed(out) if re.match(QUERY, x, re.I | re.S)), out[0])


def compiles(db, sql):
    """Can the database prepare it? Nothing is run."""
    c = connect(db)
    try:
        c.execute("EXPLAIN " + sql); return True
    except Exception:
        return False
    finally:
        c.close()


QUERY = r"\s*(?:--[^\n]*\n\s*|/\*.*?\*/\s*)*\(*\s*(?:SELECT\b|VALUES\b|WITH\s+(?:RECURSIVE\s+)?[\w\"`\[\]]+\s*(?:\([^)]*\)\s*)?AS\b)"


def read_sql(t, db):
    """Our own reader, the same for both prompts. The last query in the last piece between code fences that has one, whatever its tag and whether or not the fence is closed.
    Without one: the reply from its first line that starts a query, or, as the old prompt ends in SELECT, SELECT and the reply; whole or up to the first empty line; the first of
    these that the database can prepare."""
    t = re.sub(r"</?answer>", "\n", unthink(t).replace("\0", "").replace("~~~", "```")); parts, c = t.split("```"), []
    for n, s in enumerate(parts if len(parts) > 1 else []):                                                           # every piece, so that a doubled or missing fence loses nothing
        s = last_query(re.sub(r"^[ \t]*(?!(?:select|with|values)\b)\w+[ \t]*(?=\n|\s*(?:select|with|values)\b)", "", s, flags=re.I) if n else s)
        if re.match(QUERY, s, re.I | re.S) and (n or compiles(db, s)):
            c.append(s)
        elif n % 2 and s and compiles(db, "SELECT " + s):
            c.append("SELECT " + s)
    if c:
        return c[-1]
    t = re.sub(r"(?<!`)`((?:SELECT|WITH)\b[^`\n]*)`", r"\n\n\1\n\n", parts[0], flags=re.I).strip()                      # a query between single quotes of code
    if not t:
        return ""
    m = re.search(r"(?im)^\s*(?:SELECT|WITH)\b", t)
    for s in ([t] if m and m.start() == 0 else []) + ["SELECT " + t] + ([t[m.start():]] if m else []):
        c += [first_statement(s), first_statement(re.split(r"\n\s*\n", s.strip())[0])]
    i = re.search(r"\b(?:SELECT|WITH)\b.*", t, re.S)                                                                  # a query inside a sentence
    c += [first_statement(i.group(0)), first_statement(i.group(0).split("\n")[0])] if i else []
    return next((s for s in c if compiles(db, s)), c[0])


# --- BIRD, grader: the same rows as the gold query, order and repeats ignored (both official graders). Officially 30 seconds for both queries together (old) and 10 (new); ours 30 ------------------------------------------
READ_ONLY = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33}                                        # 33: recursive queries


NOW = "2026-12-27 12:00:00"


def fix_now(sql):
    """'Now' is one fixed moment for every query, the gold ones too. A few ask for ages or for days since a date; their rows would change with the day on which they are graded, and one
    (178, new version) with every thousandth of a second, so that no reply could ever be right."""
    sql = re.sub(r"""(['"])now\1""", f"'{NOW}'", sql, flags=re.I); sql = re.sub(r"\bCURRENT_TIMESTAMP\b", f"'{NOW}'", sql, flags=re.I); sql = re.sub(r"\bCURRENT_DATE\b", f"'{NOW[:10]}'", sql, flags=re.I)
    sql = re.sub(r"\bCURRENT_TIME\b", f"'{NOW[11:]}'", sql, flags=re.I); sql = re.sub(r"\b(date|time|datetime|julianday|unixepoch)\(\s*\)", rf"\1('{NOW}')", sql, flags=re.I)
    return re.sub(r"\bstrftime\(\s*('[^']*')\s*\)", rf"strftime(\1, '{NOW}')", sql, flags=re.I)


def rows(db, sql, seconds=30, most=2_000_000):
    """The set of rows, or a word that says what went wrong."""
    if not (sql or "").strip():
        return "empty"
    sql = fix_now(sql)
    c = connect(db); end = time.time() + seconds
    c.execute("PRAGMA temp_store=MEMORY"); c.execute("PRAGMA hard_heap_limit=1500000000")                                              # a runaway query fails instead of filling the disk
    c.set_authorizer(lambda what, a, b, d, e: sqlite3.SQLITE_OK if what in READ_ONLY and (b or "").lower() != "load_extension" else sqlite3.SQLITE_DENY)
    c.set_progress_handler(lambda: int(time.time() > end), 10000)
    try:
        out, cur = set(), c.execute(sql)
        for n, r in enumerate(cur):
            out.add(r)
            if n > most or (n % 1000 == 0 and time.time() > end):
                return "too many rows" if n > most else "time"
        return out
    except sqlite3.OperationalError as e:
        return "time" if "interrupted" in str(e) else "error: " + str(e)[:80]
    except Exception as e:
        return "error: " + type(e).__name__
    finally:
        c.close()


# --- AGIEval -----------------------------------------------------------------------------------------------------------------------------------------
SUBJECT = {"gaokao-biology": "生物", "gaokao-chemistry": "化学", "gaokao-physics": "物理"}


def agi_old(q):
    n = len(q["options"]); n = 4 if n == 1 else n
    return [{"role": "system", "content": "You are a helpful AI assistant."}, {"role": "user", "content": (q["passage"] or "") + "问题：" + q["question"] + " " + "选项：" + " ".join(q["options"]) + "\n" + f"答案：从A到{'ABCDEFG'[n - 1]}, 我们应选择"}]


def agi_new(q):
    return [{"role": "user", "content": f"以下是一道中国高考{SUBJECT[q['part']]}选择题，请选择正确的答案。\n{(q['passage'] or '') + q['question']}\n" + "\n".join(q["options"] or []) + "\n答案是： "}]


def unthink(t):
    """Without the thinking that some providers leave in the reply. Most return it apart, so a reader must not see it for a few models only."""
    return re.sub(r"^.*</think(?:ing)?>", "", t or "", flags=re.S).strip()


def read_agi_old(t, part):
    """The first capital letter from A to F; in physics every such letter counts, so a reply that names two is wrong (official rule for a subject that had several right answers)."""
    m = re.findall("[A-F]", t or "")
    return "".join(sorted(set(m))) if part == "gaokao-physics" else (m[0] if m else "")


# The official patterns in their order, one a line; @ stands for the letters allowed. The last two are its "cushion".
PATTERNS = [p.replace("@", "[ABCDE]") for p in r"""
答案是?\s*(@)
答案是?\s*：\s*(@)
答案是?\s*:\s*(@)
答案选项应?该?是\s*(@)
答案选项应?该?为\s*(@)
答案应该?是\s*(@)
答案应该?选\s*(@)
答案选项为?\s*：\s*(@)
答案选项为?\s+\(?\*?\*?(@)\*?\*?\)?
答案选项是?\s*:\s*(@)
答案为\s*(@)
答案选\s*(@)
选择?\s*(@)
故选?\s*(@)
只有选?项?\s?(@)\s?是?对
只有选?项?\s?(@)\s?是?错
只有选?项?\s?(@)\s?不?正确
只有选?项?\s?(@)\s?错误
说法不?对选?项?的?是\s?(@)
说法不?正确选?项?的?是\s?(@)
说法错误选?项?的?是\s?(@)
(@)\s?是正确的
(@)\s?是正确答案
选项\s?(@)\s?正确
所以答\s?(@)
所以\s?(@[.。$]?$)
所有\s?(@[.。$]?$)
[\s，：:,](@)[。，,\.]?$
[\s，,：:][故即](@)[。\.]?$
[\s，,：:]因此(@)[。\.]?$
[是为。]\s?(@)[。\.]?$
因此\s?(@)[。\.]?$
显然\s?(@)[。\.]?$
答案是\s?(\S+)(?:。|$)
答案应该是\s?(\S+)(?:。|$)
答案为\s?(\S+)(?:。|$)
(?i)ANSWER\s*:\s*(@)
[Tt]he answer is:?\s+\(?(@)\)?
[Tt]he answer is:?\s+\(?\*?\*?(@)\*?\*?\)?
[Tt]he answer is option:?\s+\(?(@)\)?
[Tt]he correct answer is:?\s+\(?(@)\)?
[Tt]he correct answer is option:?\s+\(?(@)\)?
[Tt]he correct answer is:?.*?boxed{(@)}
[Tt]he correct option is:?.*?boxed{(@)}
[Tt]he correct answer option is:?.*?boxed{(@)}
[Tt]he answer to the question is:?\s+\(?(@)\)?
^选项\s?(@)
^(@)\s?选?项
(?:\s|^)(@)(?:[\s。，,：:.]|$)
1.\s?(.*?)$
1.\s?(@)[.。$]?$
(@):
(@)
""".strip("\n").split("\n")]


def read_agi_new(t, part):
    """OpenCompass: in physics the first run of letters A to D; else the first pattern that is found, then the first of A to E in what it caught."""
    if part == "gaokao-physics":
        m = re.search("([A-D]+)", t or ""); return m.group(1) if m else ""
    t = (t or "").strip()
    for p in PATTERNS:
        m = re.search(p, t, re.S)
        if m:
            s = m.group(1) or m.group(0)
            for i in "ABCDE":
                if i in s:
                    return i
    return ""


def read_agi_strict(t):
    """Our own reader, the same for both prompts, from sure to less sure: the last box, if a letter stands in it; the last letter called the answer; a first or last line that is only
    a letter; the last one called the right option (or the wrong one, where that is asked); 'only X is right'; the last one chosen, or named as 'the option is X'; the only one called right; a first or last line
    that starts with a letter; the only option named in the last paragraph, or in the whole reply. Letters that are called wrong or are not chosen do not count. A reply that ends by
    naming several letters, or none: nothing."""
    t = unicodedata.normalize("NFKC", t or ""); t = re.sub(r"\\(?:text|mathrm|mathbf|textbf|displaystyle|quad|qquad|,|;|!)(?![a-z])", " ", t); t = re.sub(r"[*_`$#\"'“”]", "", t)
    wrong, end, sep = r"(?:错|不正确|不对|不符|不选|incorrect|wrong|false|not correct)", r"(?![A-Za-z0-9])", r"\s*(?:和|与|及|、|,|;|/|and\b|or\b|或)?\s*"
    t = re.sub(r"\(\s*([A-D])\s*\)\s*\1(?![A-Za-z0-9])", r"(\1)", t); tail = ([x for x in t.split("\n") if x.strip()] or [""])[-1]                 # "(A)A"
    if len(set(re.findall(r"boxed\s*\{\s*\(?\s*([A-D])\s*\)?\s*\}", tail))) > 1:                                                             # two boxes, two letters
        return ""
    for box in re.findall(r"boxed\s*(\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})", t)[::-1][:1]:
        x = re.sub(r"[{}()\[\]]", " ", box).strip()
        if re.fullmatch(r"[A-D](?:" + sep + r"[A-D])+", x):
            return ""
        m = re.match(r"(?:选项)?\s*([A-D])\s*(?=$|[^A-Za-z0-9\s,、=^/+-]|\s+[^A-D=^/+\s-])", x) or re.search(r"(?:选项?|[Oo]ption|答案)\s*:?\s*([A-D])\s*$", x)
        if m:
            return m.group(1)
    named = lambda s: set(re.findall(r"\(\s*([A-D])\s*\)", s) + re.findall(r"(?:选项|[Oo]ption)\s*:?\s*\(?\s*([A-D])" + end, s))
    x = re.search(r"(?:答案|[Aa]nswer)\s*(?:是|为|is|:)(.*)$", tail)
    if x and len(named(x.group(1))) > 2 and not re.search(wrong, x.group(1)):                                                                 # all options copied behind the word "answer"
        return ""
    blocks = [x for x in re.split(r"\n\s*\n", t) if x.strip()]; last, whole = named(blocks[-1]) if blocks else set(), named(t)
    t = re.sub(r"\(\s*\)", "□", t); t = re.sub(r"\([^()\n]*" + wrong + r"[^()\n]*\)", " ", t); t = re.sub(r"[()【】「」\[\]]", " ", t); t = re.sub(r"[{}\\]", " ", t).strip()
    bad = r"\s*(?:选?项|选项)?\s*(?:均|都|是|为|is|are)?\s*(?:the\s+)?" + wrong
    more = r"[ \t]*(?:和|与|及|、|,|;|/|and\b|or\b|或|[ \t])[ \t]*(?:选项)?[A-D]" + end
    one = r"([A-D])" + end + r"(?!" + bad + r")(?!" + more + r"(?!(?:\s*(?:和|与|、|,)\s*[A-D]" + end + r")*" + bad + r"))"
    no, link = r"(?<!不)(?<!若)(?<!如果)(?<!假如)(?<!能)(?<!not )", r"\s*(?:应该|应当|应)?\s*(?:是|为|选|is|:|\s)*(?:选项|[Oo]ption)?\s*:?\s*"
    lines = [x.strip() for x in t.split("\n") if x.strip()]; alone = [x for x in lines[:1] + lines[-1:] if re.fullmatch(r"(?:选项)?\s*[A-D]\s*(?:选?项)?\s*[.。]?", x)]
    if lines and re.search(no + r"(?<!其他)(?<!其余)(?<!other )(?:答案|[Aa]nswers?|选择?|(?:选项|说法|叙述|statements?|options?))" + link.replace("is", "is|are") + r"[A-D]" + more + r"(?!" + bad + r")(?![^。.\n]*" + wrong + r")", lines[-1]):
        return ""
    for p in (no + r"(?:答案|最终结果|答(?=\s*:)|[Aa]nswer|ANSWER)\s*(?:选项|[Oo]ption|[Cc]hoice)?" + link + one, None,
              no + r"(?:故选|应选择?|应该选择?|因此选择?|所以选择?|[Cc]orrect (?:option|choice|one|statement)|(?:正确|错误|不正确|符合题意|符合条件|符合要求)的?(?:选项|说法|叙述|陈述|一项|描述|方程式)?(?=\s*(?:是|为|:)))" + link + one,
              r"(?:只有|[Oo]nly)\s*(?:选项|[Oo]ption|statement)?\s*([A-D])" + end + r"\s*(?:选?项)?\s*(?:是|is)?\s*(?:正确|符合|对的|correct|true|right)",
              no + r"(?:选择|选(?!项)|choose|choice|是\s*选项|为\s*选项|对应于?\s*(?:选项)?|corresponds? to\s*(?:option)?|matches\s*(?:option)?)\s*:?\s*" + one, no + r"(?<!其他)(?<!其余)(?:选项|一项)\s*(?:是|为)\s*:?\s*" + one):
        m = [re.search("[A-D]", x).group(0) for x in alone] if p is None else re.findall(p, t)
        if m:
            return m[-1]
    m = set(re.findall(r"(?<![A-Za-z])([A-D])\s*(?:选?项)?\s*(?:是|is)?\s*(?:the\s+)?(?:正确|correct)", t))
    if len(m) == 1:
        return m.pop()
    for x in lines[:1] + lines[-1:]:
        m = re.match(one + r"\s*(?:[.。:、,]|$)", x)
        if m:
            return m.group(1)
    return next((x.pop() for x in (last, whole) if len(x) == 1), "")
