"""Verify a downloaded version 1 to 4 draw protocol: python verify.py results.json."""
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
    s=r['snapshot']; require(type(s['version']) is int and s['version'] in (1,2,3,4),'Unsupported version')
    digest=hashlib.sha256(json.dumps(s,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    require(digest==r['sha256'],'Hash mismatch')
    require(isinstance(s['words'], list) and (s['words'] or s['version']==3) and
            all(isinstance(w, str) and w.isalnum() and w == norm(w) for w in s['words']),
            'Invalid code words')
    require(isinstance(s['all'], list) and isinstance(r['trace'], list), 'Invalid lists')
    modern=s['version']>=2
    pets=s['pets'] if modern else False
    if s['version']==4:
        categories=s['categories']
        require(pets is True and isinstance(categories,list) and len(categories)==s['count']
                and all(isinstance(row,list) and row for row in categories)
                and [w for row in categories for w in row]==s['words']
                and len(set(s['words']))==len(s['words']),'Invalid categories')
        labels=[' / '.join(row) for row in categories]
        groups={word:label for row,label in zip(categories,labels) for word in row}
    else:
        labels=['Кошки','Собаки']
        groups={'кот':'Кошки','кошка':'Кошки','собака':'Собаки'}
        require(type(pets) is bool and (not pets or (s['count']==2 and
                {groups.get(w) for w in s['words']}==set(groups.values()))),'Invalid groups')
    def name(p): return ' '.join(norm(p['name']).split())
    def uid(p): return profile(re.split('[?#]',p['id'])[0])
    ids={}
    if modern:
        for p in s['all']:
            if isinstance(p,dict) and isinstance(p.get('id'),str) and p['id']:
                require(isinstance(p['name'],str) and uid(p),'Invalid profile')
                ids.setdefault(name(p),set()).add(uid(p))
    seen=set(); eligible=[]; excluded=[]
    for p in s['all']:
        require(isinstance(p, dict) and set(p) == {'id', 'name', 'comment'} and
                all(isinstance(v, str) for v in p.values()) and
                p['name'].strip() and p['comment'].strip(), 'Invalid comment')
        key='id:'+profile(p['id']) if p['id'] else 'name:'+norm(p['name'])
        word=next((t for t in re.findall(r'[^\W_]+',norm(p['comment'])) if t in s['words']),None)
        if s["words"] and not word: excluded.append(dict(p,reason='Нет кодового слова')); continue
        if modern:
            known=ids.get(name(p),set())
            require(p['id'] or len(known)<2,'Ambiguous name')
            key='id:'+uid(p) if p['id'] else 'id:'+next(iter(known)) if known else 'name:'+name(p)
        if key in seen: excluded.append(dict(p,reason='Повтор участника')); continue
        seen.add(key); eligible.append(dict(p,group=groups[word]) if pets else p)
    require(eligible==s['eligible'] and excluded==s['excluded'],'Filtering mismatch')
    require(type(s['count']) is int and 1<=s['count']<=min(100,len(eligible)),'Invalid count')
    pool=[dict(p,number=i+1) for i,p in enumerate(eligible)]; winners=[]
    for t in r['trace']:
        require(len(winners)<s['count'],'Extra trace')
        candidates=pool
        if pets:
            group=labels[len(winners)]
            candidates=[p for p in pool if p['group']==group]
        n=len(candidates); x=t['value']; require(len(winners)<s['count'] and n>0 and type(t['range']) is int and t['range']==n and type(x) is int and 0<=x<2**32,'Invalid trace')
        accepted=x<(2**32//n)*n; require(t['accepted'] is accepted,'Invalid acceptance')
        if accepted:
            winner=candidates[x%n]
            winners.append(winner)
            pool.remove(winner)
    require(len(winners)==s['count'] and winners==r['winners'] and all(type(w['number']) is int for w in r['winners']),'Winner mismatch')
    return digest
if __name__=='__main__':
    try:
        print('OK:',verify(json.load(open(sys.argv[1],encoding='utf-8'))))
    except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
        sys.exit('FAIL: '+str(e))
