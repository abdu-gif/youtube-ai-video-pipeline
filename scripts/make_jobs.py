import json, sys
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8"))
jobs = []
n = 0
for sc in d["scenes"]:
    for k, p in enumerate(sc["prompts"]):
        n += 1
        who = []
        if "MEGAN" in p:
            who.append("Megan")
        if "YUKI" in p:
            who.append("Yuki")
        text = p.replace("MEGAN", "Megan").replace("YUKI", "Yuki")
        ref = ""
        if who:
            ref = (" Use the " + " and ".join(who) + " character reference sheet" + ("s" if len(who) > 1 else "")
                   + " in this project so " + " and ".join(who) + " look exactly the same: same face, hair and age.")
        prompt = ("Generate one 16:9 image. " + text + "." + ref + " Style: " + d["style"]
                  + " Any text in the image must be short, handwritten and spelled exactly as given.")
        jobs.append({"name": f"s{n:03d}_p{sc['p']:02d}_{k}", "p": sc["p"], "k": k, "prompt": prompt})
json.dump(jobs, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(jobs))
