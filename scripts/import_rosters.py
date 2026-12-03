import json, io, urllib.request, datetime, hashlib
from pathlib import Path
import pyarrow.parquet as pq

REPO = "florentfougeres/OpenFootballBase-Data"
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"BANX-Intelligence","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()
release = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/latest"))
assets = {a["name"]: a["browser_download_url"] for a in release["assets"]}
manifest = json.loads(get(assets["manifest.json"]))
season = "2026/27"
entry = manifest["seasons"][season]["files"]["squad"]
raw = get(assets[Path(entry["path"]).name])
assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
rows = pq.read_table(io.BytesIO(raw)).to_pylist()
clubs = {}
for r in rows:
    if r["competition"] != "DEU-BL" or r["season"] != season or r.get("stint") in ("left_mid","loan_out"):
        continue
    clubs.setdefault(r["club"], []).append({"name":r["player"],"id":r.get("player_qid"),"position":r.get("position"),"number":r.get("number"),"source":r.get("source_title"),"revision":r.get("source_revid")})
assert 16 <= len(clubs) <= 18 and sum(map(len,clubs.values())) >= 300, "Unexpected coverage; preserve previous data"
p = Path("data.json")
data = json.loads(p.read_text())
data.update({"rosters":clubs,"rosterUpdatedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"rosterSource":{"url":f"https://github.com/{REPO}","release":release["tag_name"],"license":"CC BY-SA 4.0 / CC0","season":season},"status":"rosters_imported"})
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print(len(clubs),sum(map(len,clubs.values())))
