import json,sys,os,re,html,collections,statistics
d=sys.argv[1]
jobs=[]
for f in sorted(os.listdir(d)):
    p=os.path.join(d,f)
    try: j=json.load(open(p,encoding='utf-8'))
    except Exception: continue
    co=f.split('_',1)[1][:-5]
    if f.startswith('gh_'):
        for x in j.get('jobs',[]): jobs.append((co,x.get('title',''),html.unescape(x.get('content','')),x.get('absolute_url','')))
    elif f.startswith('ashby_'):
        for x in j.get('jobs',[]): jobs.append((co,x.get('title',''),x.get('descriptionPlain') or x.get('descriptionHtml',''),x.get('jobUrl','')))
    elif f.startswith('lever_') and isinstance(j,list):
        for x in j: jobs.append((co,x.get('text',''),(x.get('descriptionPlain','') or '')+' '+' '.join(l.get('content','') for l in x.get('lists',[])),x.get('hostedUrl','')))
def clean(t): return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',t)).split())
FAM=[('partner_alliance', r'partner|alliance|channel|ecosystem'),
     ('ai_architect_fde', r'applied ai|ai architect|forward deployed|ai engineer|ai solutions|deployment strategist|ai deployment'),
     ('customer_success_tam', r'customer success|technical account manager|\btam\b|customer engineer|account manager'),
     ('se_sa', r'solutions? (engineer|architect|consultant)|sales engineer|pre-?sales|field engineer|value engineer'),
     ('tech_lead_em', r'tech(nical)? lead|engineering manager|team lead|lead engineer|staff engineer|manager, (software )?engineering')]
def fam(t):
    t=t.lower()
    for n,r in FAM:
        if re.search(r,t): return n
    return None
N=r'(\d{1,3}(?:,\d{3})*|\d+)'
PAT={
 'travel_pct':r'travel[^.]{0,60}?(\d{1,2})\s*%|(\d{1,2})\s*%[^.]{0,25}travel',
 'years_exp':r'(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?years?(?:\s+of)?[^.]{0,40}?experience',
 'accounts':N+r'\s*(?:\+|-\s*\d+)?\s+(?:[a-z\-]+\s+){0,2}accounts\b',
 'partners':N+r'\s*(?:\+|-\s*\d+)?\s+(?:[a-z\-]+\s+){0,2}partners\b',
 'customers':N+r'\s*(?:\+|-\s*\d+)?\s+(?:[a-z\-]+\s+){0,2}(?:customers|clients)\b',
 'aes_supported':N+r'\s*(?:-\s*\d+)?\s+(?:account executives|aes|sales reps|account managers)\b',
 'team':r'team of\s+'+N+r'|'+N+r'\s*(?:-\s*\d+)?\s+(?:direct reports|engineers)\b',
 'usd':r'\$\s?(\d+(?:\.\d+)?)\s*(m|mm|million|k|b|billion)\+?\s*(?:in\s+)?(arr|quota|pipeline|revenue|book|portfolio|annual)',
 'sessions':N+r'\s*(?:\+|-\s*\d+)?\s+(?:[a-z\-]+\s+){0,2}(?:workshops|sessions|webinars|events|enablements|trainings|hackathons)\b',
}
out=collections.defaultdict(lambda:collections.defaultdict(list)); ex=collections.defaultdict(list); cnt=collections.Counter(); seen=set()
for co,title,body,url in jobs:
    f=fam(title)
    if not f: continue
    key=(co,title)
    t=clean(body).lower()
    if (co,title,t[:200]) in seen: continue
    seen.add((co,title,t[:200])); cnt[f]+=1
    for k,p in PAT.items():
        for m in re.finditer(p,t):
            g=[x for x in m.groups() if x]
            if not g: continue
            try: v=float(g[0].replace(',',''))
            except: continue
            if k=='years_exp' and v>25: continue
            if k in('accounts','partners','customers','team','sessions') and 1990<=v<=2035: continue
            if k=='usd':
                v=v*{'k':1e-3,'m':1,'mm':1,'million':1,'b':1e3,'billion':1e3}[g[1]]
            out[k][f].append(v)
            if k not in('years_exp',): ex[(k,f)].append((co,title,url,t[max(0,m.start()-80):m.end()+60]))
def q(v):
    v=sorted(v);n=len(v)
    if n<4: return 'n=%d vals=%s'%(n,v)
    q4=statistics.quantiles(v,n=4,method='inclusive')
    return 'n=%d min=%g q1=%g med=%g q3=%g max=%g'%(n,v[0],q4[0],q4[1],q4[2],v[-1])
print('postings by family',dict(cnt),'total jobs',len(jobs))
for k,fs in out.items():
    print('==',k)
    for f,v in fs.items(): print('  ',f,q(v))
json.dump({str(k):v[:12] for k,v in ex.items()},open(sys.argv[2],'w'),indent=1)
