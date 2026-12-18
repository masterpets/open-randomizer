"""Verify a downloaded version 1 draw protocol: python verify.py results.json."""
import hashlib, json, sys, re

def require(condition, message):
    if not condition: raise ValueError(message)

def norm(s): return s.strip().lower().replace('ё','е')
def profile(s):
    s=re.sub(r'^https?://','',norm(s))
    s=re.sub(r'^(?:www\.|m\.)?(?:vk\.com|vk\.ru)/','',s)
    s=re.sub(r'/$','',s); s=re.sub(r'^@','',s)
    return re.sub(r'^id(?=\d+$)','',s)

def verify(r):
    s=r['snapshot']; require(type(s['version']) is int and s['version']==1,'Unsupported version')
    digest=hashlib.sha256(json.dumps(s,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    require(digest==r['sha256'],'Hash mismatch')
    require(isinstance(s['words'], list) and s['words'] and
            all(isinstance(w, str) and w.isalnum() and w == norm(w) for w in s['words']),
            'Invalid code words')
    require(isinstance(s['all'], list) and isinstance(r['trace'], list), 'Invalid lists')
    seen=set(); eligible=[]; excluded=[]
    for p in s['all']:
        require(isinstance(p, dict) and set(p) == {'id', 'name', 'comment'} and
                all(isinstance(v, str) for v in p.values()) and
                p['name'].strip() and p['comment'].strip(), 'Invalid comment')
        key='id:'+profile(p['id']) if p['id'] else 'name:'+norm(p['name'])
        if not any(t in s['words'] for t in re.findall(r'[^\W_]+',norm(p['comment']))): excluded.append(dict(p,reason='Нет кодового слова')); continue
        if key in seen: excluded.append(dict(p,reason='Повтор участника')); continue
        seen.add(key); eligible.append(p)
    require(eligible==s['eligible'] and excluded==s['excluded'],'Filtering mismatch')
    require(type(s['count']) is int and 1<=s['count']<=min(100,len(eligible)),'Invalid count')
    pool=[dict(p,number=i+1) for i,p in enumerate(eligible)]; winners=[]
    for t in r['trace']:
        n=len(pool); x=t['value']; require(len(winners)<s['count'] and n>0 and type(t['range']) is int and t['range']==n and type(x) is int and 0<=x<2**32,'Invalid trace')
        accepted=x<(2**32//n)*n; require(t['accepted'] is accepted,'Invalid acceptance')
        if accepted: winners.append(pool.pop(x%n))
    require(len(winners)==s['count'] and winners==r['winners'] and all(type(w['number']) is int for w in r['winners']),'Winner mismatch')
    return digest
if __name__=='__main__':
    try:
        print('OK:',verify(json.load(open(sys.argv[1],encoding='utf-8'))))
    except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
        sys.exit('FAIL: '+str(e))
