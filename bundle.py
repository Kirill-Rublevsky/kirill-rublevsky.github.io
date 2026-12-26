"""Emit cacheable assets from the self-contained source before hashing scripts."""
from pathlib import Path
import base64, hashlib, re

def split_assets(page):
    def asset(prefix,ext,payload):
        raw=base64.b64decode(payload,validate=True)
        name=prefix+'-'+hashlib.sha256(raw).hexdigest()[:12]+'.'+ext
        Path('public',name).write_bytes(raw)
        return name

    def media(m):
        kind,encoded=m.groups()
        ext=kind.split('/')[1]
        return asset('zevs','mp3' if ext=='mpeg' else ext,encoded)

    page=re.sub(r'data:(image/webp|font/woff2|audio/mpeg|image/png);base64,([A-Za-z0-9+/=]{4000,})',media,page)
    page=page.replace('<audio id=', '<audio preload="none" id=')
    match=re.search(r"ac.decodeAudioData\(Uint8Array.from\(atob\('([A-Za-z0-9+/=]+)'\),c=>c.charCodeAt\(0\)\).buffer\)",page)
    url=asset('wheel','mp3',match[1])
    page=page.replace(match[0],"getWheelTrack().then(data=>ac.decodeAudioData(data.slice(0)))")
    page=page.replace('let wheelBuffer',"""let trackRequest
function getWheelTrack(){
 return trackRequest??=fetch('"""+url+"""').then(r=>{if(!r.ok)throw Error('audio');return r.arrayBuffer()}).catch(err=>{trackRequest=null;throw err})
}
let wheelBuffer""").replace('active=i;tabTitle(tabs[i]);','active=i;if(i===2&&clickOn)getWheelTrack().catch(()=>{});tabTitle(tabs[i]);')
    photos=re.findall(r'url\((zevs-[a-f0-9]+\.webp)\)',page)
    assert len(photos)==2
    hints=''.join('<link rel="preload" as="image" href="'+x+'" fetchpriority="high">' for x in photos)
    return page.replace('<style>',hints+'<style>',1).replace('src:url(zevs-','font-display:swap;src:url(zevs-')

