from bundle import split_assets
from guard import secure, validate
import json, os, re, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from pathlib import Path

PLAYER = "6fb3cb41-6897-4771-904b-61b84dfeba2e"
ZONE = timezone(timedelta(hours=3))
KEY = os.getenv("FACEIT_API_KEY", "").strip()
FILE = Path("public/faceit.json")
START, END = "/*FACEIT_START*/", "/*FACEIT_END*/"

def get(route):
    req = urllib.request.Request("https://open.faceit.com/data/v4/players/" + PLAYER + route,
                                 headers={"Authorization": "Bearer " + KEY})
    with urllib.request.urlopen(req, timeout=18) as res:
        return json.load(res)

def update(previous):
    account = get("")
    assert account["player_id"] == PLAYER
    game = account["games"]["cs2"]
    lifetime = get("/stats/cs2")["lifetime"]
    kd = lifetime.get("Average K/D Ratio")
    stats = dict(level=int(game["skill_level"]), elo=int(game["faceit_elo"]),
                 matches=int(lifetime["Matches"]), wins=int(lifetime["Wins"]),
                 kd=round(float(kd), 2) if kd else None, source="faceit",
                 date=datetime.now(ZONE).date().isoformat())
    assert 1 <= stats["level"] <= 10 and 0 <= stats["wins"] <= stats["matches"] and stats["elo"] >= 0
    known = {r[5]: r for r in previous["rounds"]}
    history = get("/history?game=cs2&limit=100")["items"]
    details = {}
    for item in get("/games/cs2/stats?limit=100")["items"]:
        d = item["stats"]
        details[d.get("Match Id") or d.get("Match ID") or d.get("match_id")] = d
    fresh = []
    for m in sorted(history, key=lambda x:x.get("finished_at") or 0, reverse=True):
        mid = m["match_id"]
        if mid not in details or not m.get("finished_at") or not (m.get("results") or {}).get("score"):
            continue
        if mid in known:
            break
        assert re.fullmatch("[a-f0-9-]{34,45}", mid)
        teams = m["teams"]
        side = next(k for k,v in teams.items() if any(p.get("player_id")==PLAYER for p in v["players"]))
        scores = m["results"]["score"]
        other = next(k for k in scores if k!=side)
        score = f"{int(scores[side])}:{int(scores[other])}"
        d = details.get(mid,{})
        name = str(d.get("Map") or "CS2").removeprefix("de_").replace("dust2","dust 2").title()
        name = re.sub(r"[^\w .-]", "", name)[:24]
        day = datetime.fromtimestamp(m["finished_at"],ZONE).date().isoformat()
        elo = d.get("Elo") or d.get("ELO") or d.get("elo")
        fresh.append([day,name,score,int(elo) if str(elo).isdigit() else None,None,mid])
    rows = fresh + previous["rounds"]
    if stats["matches"] - previous["stats"]["matches"] != len(fresh):
        raise ValueError("history pending")
    if fresh:
        fresh[0][3] = stats["elo"]
    elif rows[0][3] != stats["elo"] and previous["stats"]["source"]=="faceit":
        rows[0][3] = stats["elo"]
        rows[0][4] = None
    for i in range(min(len(rows)-1,max(1,len(fresh)))):
        a,b = rows[i:i+2]
        if a[3] is not None and b[3] is not None and a[4] is None:
            a[4] = a[3]-b[3]
    return {"stats":stats,"rounds":rows}

def main():
    page = Path("index.html").read_text(encoding="utf8")
    initial = page.split(START)[1].split(END)[0]
    matches = page.split("const rounds=")[1].splitlines()[0]
    data = dict(stats=json.loads(initial),rounds=json.loads(matches))
    if Path("previous.json").exists():
        old = json.loads(Path("previous.json").read_text(encoding="utf8"))
        if old.get("rounds") and old.get("stats"):
            validate(old)
            data = old
    if KEY:
        try:
            candidate = update(json.loads(json.dumps(data)))
            json.dumps(candidate,allow_nan=False)
            validate(candidate)
            data = candidate
            print("FACEIT sync OK")
        except Exception as exc:
            reason = "HTTP "+str(exc.code) if isinstance(exc,urllib.error.HTTPError) else type(exc).__name__
            print("::warning::FACEIT sync failed ("+reason+"). Keeping previous data.")
    else:
        print("Waiting for FACEIT_API_KEY")
    def encode(v):
        return json.dumps(v,allow_nan=False).replace("<",r"\u003c")
    FILE.write_text(encode(data),encoding="utf8")
    page = page.replace(START+initial+END,START+encode(data["stats"])+END)
    page = page.replace("const rounds="+matches,"const rounds="+encode(data["rounds"]))
    Path("public/index.html").write_text(secure(split_assets(page)),encoding="utf8")

if __name__=="__main__":
    main()
