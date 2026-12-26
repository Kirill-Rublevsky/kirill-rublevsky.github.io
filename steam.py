import json, time, xml.etree.ElementTree as ET
from pathlib import Path
url='https://steamcommunity.com/profiles/76561199309062393/?xml=1'
import subprocess
tree=ET.fromstring(subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','12',url]))
assert tree.findtext("steamID64")=="76561199309062393"
state=tree.findtext("onlineState","").strip().lower()
assert state in ('online','in-game','offline')
game=tree.findtext('inGameInfo/gameName','').strip()[:90] if state=='in-game' else ''
if state=='in-game' and not game: game=tree.findtext("stateMessage","").split('>')[-1].strip()[:90]
try:
    previous=json.loads(Path("steam.json").read_text(encoding="utf8"))
except (OSError,ValueError):
    previous={}
now=int(time.time()*1000)
last=game or (previous.get("lastGame","") if now-previous.get("lastAt",0)<7*86400000 else "")
Path('steam.json').write_text(json.dumps(dict(online=state!='offline',game=game,at=now,lastGame=last,lastAt=now if game else previous.get('lastAt',0))).replace('<',r'\u003c'),encoding='utf8')


