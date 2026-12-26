import base64, hashlib, re

def secure(page):
    page = page.replace('\r\n','\n')
    scripts = re.findall(r'<script>(.*?)</script>',page,re.S)
    assert len(scripts)==3
    hashes = ' '.join("'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'" for s in scripts)
    policy = ("default-src 'none'; script-src "+hashes+"; script-src-attr 'none'; "
              "img-src data: 'self'; style-src 'unsafe-inline'; font-src data: 'self'; media-src data: 'self'; "
              "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; "
              "frame-src 'none'; worker-src 'none'; upgrade-insecure-requests")
    tag = '<meta http-equiv="Content-Security-Policy" content="'+policy+'">'
    return re.sub(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">',lambda _:tag,page,count=1)

def validate(data):
    s=data['stats']
    assert all(type(s[k]) is int and s[k]>=0 for k in ('wins','matches','level','elo'))
    assert s['kd'] is None or type(s['kd']) in (int,float)
    assert re.fullmatch(r'\d{4}-\d\d-\d\d',s['date'])
    assert s['source'] in ('faceit','analyser')
    assert 0<len(data['rounds'])<=50000
    for day,name,score,elo,delta,mid in data['rounds']:
        assert re.fullmatch(r'\d{4}-\d\d-\d\d',day)
        assert re.fullmatch(r'[\w .-]{1,48}',name)
        assert re.fullmatch(r'\d{1,4}:\d{1,4}',score)
        assert all(v is None or type(v) is int for v in (elo,delta))
        assert re.fullmatch(r'[0-9a-f-]{34,45}',mid)

