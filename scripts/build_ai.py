"""Build the AI-illustration video: Ken Burns per image, timed to paragraphs, voiceover,
burned captions, habit titles.
usage: python -I build_ai.py <img_dir> <work_dir> <ffmpeg_bin> <voiceover.mp3> <subs.srt> <out.mp4> [project_dir]
project_dir holds paras.json and flow_jobs.json (default: this script's folder).
Habit titles below are for the 11-habits video: edit `titles` for each new video.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

S = sys.argv[7] if len(sys.argv) > 7 else os.path.dirname(os.path.abspath(__file__))
IMG, WORK, BIN, VO, SRT, OUT = sys.argv[1:7]
FF = os.path.join(BIN, "ffmpeg.exe")
FP = os.path.join(BIN, "ffprobe.exe")
FPS = 30
os.makedirs(os.path.join(WORK, "kb"), exist_ok=True)

paras = json.load(open(os.path.join(S, "paras.json"), encoding="utf-8"))
jobs = json.load(open(os.path.join(S, "flow_jobs.json"), encoding="utf-8"))
dur = float(subprocess.check_output([FP, "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", VO]).decode().strip())
total = round(dur * FPS)

# images per paragraph (only those that exist)
byp = {}
for j in jobs:
    f = os.path.join(IMG, j["name"] + ".webp")
    if os.path.exists(f) and os.path.getsize(f) > 5000:
        byp.setdefault(j["p"], []).append((j["k"], f))
missing = [j["name"] for j in jobs if not os.path.exists(os.path.join(IMG, j["name"] + ".webp"))]
print("missing images:", missing, flush=True)

# segments: paragraph p runs from its start to the next paragraph's start;
# a paragraph without images is folded into the previous one that has images
segs = []  # [start_sec, [files]]
for p in range(len(paras)):
    st = 0.0 if p == 0 else paras[p]["start"]
    if p in byp:
        segs.append([st, [f for _, f in sorted(byp[p])]])
    elif not segs:
        continue
shots = []
for i, (st, files) in enumerate(segs):
    en = dur if i == len(segs) - 1 else segs[i + 1][0]
    if i == 0:
        st = 0.0
    n = len(files)
    for k, f in enumerate(files):
        a = round((st + (en - st) * k / n) * FPS)
        b = round((st + (en - st) * (k + 1) / n) * FPS)
        shots.append([a, b, f])
for i in range(len(shots)):
    shots[i][0] = 0 if i == 0 else shots[i - 1][1]
shots[-1][1] = total
print("shots", len(shots), flush=True)

MOVES = ["in", "out", "left", "right", "in", "up"]


def kb(i):
    a, b, f = shots[i]
    frames = b - a
    out = os.path.join(WORK, "kb", f"{i:04d}.mp4")
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return
    m = MOVES[i % len(MOVES)]
    N = max(frames - 1, 1)
    zmax = 1.12
    if m == "in":
        z, x, y = f"1+{zmax-1}*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif m == "out":
        z, x, y = f"{zmax}-{zmax-1}*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif m == "left":
        z, x, y = f"{zmax}", f"(iw-iw/zoom)*(1-on/{N})", "ih/2-(ih/zoom/2)"
    elif m == "right":
        z, x, y = f"{zmax}", f"(iw-iw/zoom)*on/{N}", "ih/2-(ih/zoom/2)"
    else:  # up
        z, x, y = f"{zmax}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-on/{N})"
    vf = (f"scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,setsar=1,"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1920x1080:fps={FPS},format=yuv420p")
    subprocess.run([FF, "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", f,
                    "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "19", out], check=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(kb, range(len(shots))))
print("kenburns done", flush=True)

lst = os.path.join(WORK, "kb.txt")
with open(lst, "w") as fh:
    for i in range(len(shots)):
        fh.write(f"file 'kb/{i:04d}.mp4'\n")
silent = os.path.join(WORK, "video_silent.mp4")
subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent],
               check=True, cwd=WORK)

# captions: clean up and copy next to WORK so the subtitles filter path is simple
txt = open(SRT, encoding="utf-8-sig").read()
txt = re.sub(r"(\d) \.(\d\d)", r"\1:\2", txt)
open(os.path.join(WORK, "subs.srt"), "w", encoding="utf-8").write(txt)

titles = [(5, "HABIT 1", "Light Before Anything Else"), (9, "HABIT 2", "Warm Water Before Coffee"),
          (14, "HABIT 3", "A Breakfast That Lasts"), (20, "HABIT 4", "Ten More Minutes of Walking"),
          (25, "HABIT 5", "A Caffeine-Free Drink Within Reach"), (30, "HABIT 6", "Stop at Eighty Percent"),
          (36, "HABIT 7", "Ten Minutes of Green"), (41, "HABIT 8", "A Short, Planned Rest"),
          (46, "HABIT 9", "Switch to a Gentler Tea"), (51, "HABIT 10", "An Earlier, Lighter Dinner"),
          (55, "HABIT 11", "A Warm Soak Before Bed")]
font = "C\\:/Windows/Fonts/arialbd.ttf"
filters = ["subtitles=subs.srt:force_style='FontName=Arial,FontSize=17,Bold=1,PrimaryColour=&H00FFFFFF,"
           "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=38'"]
for p, h, t in titles:
    st = paras[p]["start"] + 0.3
    en_ = f"between(t,{st:.2f},{st + 4.5:.2f})"
    filters.append(f"drawbox=x=0:y=70:w=iw:h=150:color=black@0.55:t=fill:enable='{en_}'")
    filters.append(f"drawtext=fontfile='{font}':text='{h}':fontcolor=0xF2C14E:fontsize=46:"
                   f"x=90:y=85:enable='{en_}'")
    filters.append(f"drawtext=fontfile='{font}':text='{t}':fontcolor=white:fontsize=58:"
                   f"x=90:y=140:enable='{en_}'")
fpath = os.path.join(WORK, "filters.txt")
open(fpath, "w", encoding="utf-8").write(",\n".join(filters))
subprocess.run([FF, "-v", "error", "-stats", "-y", "-i", "video_silent.mp4", "-i", VO,
                "-/filter:v", "filters.txt", "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
               check=True, cwd=WORK)
print("done", OUT, flush=True)
