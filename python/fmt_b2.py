# Movement of single models in B2 (October to December 2024, identical questions that want a call) with the maintainers' reader and with ours: development for notes/rules_format_frozen.md, section 8. No test.
#   .venv/bin/python python/fmt_b2.py      reads the opened files of the leaderboard, writes results/fmt_b2.csv
import sys, os, re, csv, glob, collections, subprocess, numpy as np, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fmt_check as k
from fmt_read import lenient, grade
P="simple multiple parallel parallel_multiple live_simple live_multiple live_parallel live_parallel_multiple".split(); D={"2024-10-21":"1fe2cde","2024-12-06":"d7e52e5"}
def qs(v):
    Q={}
    for part in P:
        f=glob.glob(f"data/ext/bfcl/files/{v}/**/BFCL_v3_{part}.json",recursive=True); a=[x for x in f if "possible_answer" in x][0]; q=[x for x in f if "possible_answer" not in x][0]; A={x["id"]:x["ground_truth"] for x in k.rows(open(a).read())}
        for x in k.rows(open(q).read()):
            if x["id"] in A: Q[x["id"]]=(x["function"],A[x["id"]],part)
    return Q
I={r["id"] for r in csv.DictReader(open("results/bfcl_questions.csv")) if r["case"]=="B2" and r["label"]=="identical"}
M={r["model"]:(r["family"],r["group"]) for r in csv.DictReader(open("results/bfcl_models.csv")) if r["case"]=="B2" and r["group"] in ("T2 and T3","control")}
def tree(day):
    J=collections.defaultdict(dict)
    for l in subprocess.run(["git","-C",k.REPO,"ls-tree","-r","HEAD",day+"/"],capture_output=True,text=True).stdout.splitlines():
        h,p=l.split("\t"); q=p.strip('"').split("/"); part=re.sub(r"^BFCL_v\d_|(_result|_score)?\.json$","",q[-1])
        if len(q)>=4 and part in P and q[2] in M: J[q[2],part][q[1]]=h.split()[2]
    return J
def one(a):
    m,day,F=a; Q=qs(D[day]); out={}
    for part,h in F:
        R,Sc=k.blobs([h["result"],h["score"]]); W={}; ids=[str(r["id"]) for r in R]
        for x in Sc[1:]:
            i=(x.get("prompt") or {}).get("id") if isinstance(x.get("prompt"),dict) else None
            if i is None: i=x["id"] if isinstance(x["id"],str) else ids[x["id"]-1]
            W[str(i)]=1
        for r in R:
            i=str(r["id"])
            if i not in I or i not in Q: continue
            f,an,kind=Q[i]; x=r["result"]; s=i not in W; v=[s]
            for w in "AB":
                L=lenient(x,f,w) if isinstance(x,str) else []; v.append(grade(L,f,an,kind) if L else s)
            out[i]=v
    return m,day,out
if __name__=="__main__":
    J=collections.defaultdict(list)
    for day in D:
        for (m,part),h in tree(day).items():
            if len(h)==2: J[m,day].append((part,h))
    with cf.ProcessPoolExecutor(8) as E: Z={(m,d):o for m,d,o in E.map(one,[(m,d,F) for (m,d),F in J.items()])}
    out = []
    for g in ("T2 and T3","control"):
        ms=[m for m in M if M[m][1]==g and (m,"2024-10-21") in Z and (m,"2024-12-06") in Z]; q=sorted(set.intersection(*[set(Z[m,d]) for m in ms for d in D])); X=np.array([[[Z[m,d][i] for i in q] for d in D] for m in ms],float)*100
        Y=np.stack([X[:,:,:,j] for j in range(3)],1)
        def V(Y): M_,C,Q=Y.shape; r=Y-Y.mean(1,keepdims=True)-Y.mean(0,keepdims=True)+Y.mean((0,1),keepdims=True); return ((r.sum(2)**2-(r**2).sum(2)).sum(1))/(Q*(Q-1))*M_/((M_-1)*(C-1))
        s=lambda v: np.sqrt(np.maximum(v,0)); O=Y[:,0]; print(g,len(ms),"models",len(q),"questions")
        for j,w in ((0,"official"),(1,"A"),(2,"B")):
            L=Y[:,j]; u=((L>O).sum((1,2))/np.maximum((O<50).sum((1,2)),1)+(L<O).sum((1,2))/np.maximum((O>50).sum((1,2)),1)); T=O*(1-u)[:,None,None]
            out.append(["new prompt" if g != "control" else "old set-up", w, len(ms), len(q), *("%.4f" % x for x in ((L[:, 1] - L[:, 0]).mean(), s(V(L)).mean(), s(V(T)).mean()))])
    with open("results/fmt_b2.csv", "w", newline="") as f: w = csv.writer(f); w.writerow("models reader n questions average_change movement control".split()); w.writerows(out)
    print(open("results/fmt_b2.csv").read())
