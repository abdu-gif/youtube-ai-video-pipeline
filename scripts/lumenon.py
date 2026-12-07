import json, os, sys, time, urllib.request

BASE = "https://lumenon.ai/api"
KEY = os.environ["LMN_KEY"]


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "Authorization": "Bearer " + KEY,
        "Content-Type": "application/json",
        "User-Agent": "voiceover-script/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


cmd = sys.argv[1]
if cmd == "info":
    print("credits", call("GET", "/v1/labs/credits"))
    print("assets", json.dumps(call("GET", "/v1/tts/voice-assets?limit=100"), indent=1)[:4000])
    text = open(sys.argv[2], encoding="utf-8-sig").read()
    print("estimate", call("POST", "/v1/tts/nova/estimate", {"content": text}))
elif cmd == "create":
    text = open(sys.argv[2], encoding="utf-8-sig").read()
    print(call("POST", "/v1/tts/nova", {"title": sys.argv[4], "content": text,
                                         "voice_asset_id": sys.argv[3], "tts_model": "nova-2"}))
elif cmd == "poll":
    while True:
        s, t = call("GET", "/v1/tts/nova/" + sys.argv[2])
        st = t.get("status") if isinstance(t, dict) else None
        print(st, t.get("process_percentage") if isinstance(t, dict) else t, flush=True)
        if st in ("completed", "failed") or s != 200:
            print(json.dumps(t, indent=1))
            break
        time.sleep(10)
elif cmd == "credits":
    print(call("GET", "/v1/labs/credits"))
