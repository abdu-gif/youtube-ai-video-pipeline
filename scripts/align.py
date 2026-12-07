import json, re, sys, difflib

narr = open(sys.argv[1], encoding="utf-8-sig").read()
stt = json.load(open(sys.argv[2], encoding="utf-8"))
paras = [p.strip() for p in re.split(r"\n\s*\n", narr) if p.strip()]

def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())

# STT word list with interpolated times
sw, st = [], []
for seg in stt["segments"]:
    w = words(seg["text"])
    for i, x in enumerate(w):
        sw.append(x)
        st.append(seg["start"] + (seg["end"] - seg["start"]) * i / max(len(w), 1))

# script words with paragraph index
pw, pidx = [], []
for k, p in enumerate(paras):
    for x in words(p):
        pw.append(x); pidx.append(k)

sm = difflib.SequenceMatcher(None, pw, sw, autojunk=False)
mapping = {}
for a, b, n in sm.get_matching_blocks():
    for i in range(n):
        mapping[a + i] = b + i

starts = []
for k in range(len(paras)):
    idxs = [i for i, v in enumerate(pidx) if v == k]
    t = None
    for i in idxs[:15]:
        if i in mapping:
            t = st[mapping[i]] - (i - idxs[0]) * 0.4
            break
    starts.append(max(t, 0) if t is not None else None)
# fill gaps
for k in range(len(starts)):
    if starts[k] is None:
        starts[k] = starts[k - 1] + 5 if k else 0
out = []
for k, p in enumerate(paras):
    end = starts[k + 1] if k + 1 < len(paras) else stt["duration"]
    out.append({"i": k, "start": round(starts[k], 2), "end": round(end, 2), "text": p})
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), indent=1)
for o in out:
    print(f'{o["i"]:3d} {o["start"]:7.1f}-{o["end"]:7.1f} {o["text"][:70]}')
