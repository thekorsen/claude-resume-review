import csv,sys,re,statistics,collections,json
csv.field_size_limit(10**9)
lc_path, atlas_path = sys.argv[1], sys.argv[2]
NUM=r'(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|m|mm|million|billion|bn|b|thousand)?\s*\+?'
MULT={'k':1e3,'thousand':1e3,'m':1e6,'mm':1e6,'million':1e6,'b':1e9,'bn':1e9,'billion':1e9}
def val(n,u):
    x=float(n.replace(',',''))
    return x*MULT.get((u or '').lower(),1)
ADJ=r'(?:[a-z\-]+\s+){0,2}'
LEAD=r'(manag|supervis|\bled\b|\blead|direct|oversaw|oversee|hired|built|mentor|coach|train)'
P={
 'team_size':[ (r'team\s+(?:of\s+)?(?:over\s+|more\s+than\s+|up\s+to\s+|approximately\s+|about\s+)?'+NUM, None),
               (NUM+r'\s+'+ADJ+r'(direct reports|employees|engineers|staff members|staff|people|associates|team members|consultants|developers|reps|representatives|subordinates|technicians|analysts)\b', LEAD)],
 'accounts':[(NUM+r'\s+'+ADJ+r'accounts\b', None)],
 'clients_customers':[(NUM+r'\s+'+ADJ+r'(clients|customers)\b', None)],
 'partners':[(NUM+r'\s+'+ADJ+r'(partners|resellers|distributors|dealers|vendors|suppliers)\b', None)],
 'users':[(NUM+r'\s+'+ADJ+r'(users|end-users|end users|employees)\b', r'(support|system|application|rollout|deploy|migrat|implement|users)')],
 'attendees':[(NUM+r'\s+'+ADJ+r'(attendees|participants|trainees|learners|guests|delegates|students)\b', None)],
 'sessions_events':[(NUM+r'\s+'+ADJ+r'(workshops|training sessions|sessions|seminars|webinars|events|trainings|presentations|demos|demonstrations|conferences|classes|courses)\b', None)],
 'projects':[(NUM+r'\s+'+ADJ+r'(projects|implementations|deployments|engagements|programs)\b', None)],
 'sites_locations':[(NUM+r'\s+'+ADJ+r'(locations|sites|stores|branches|offices|countries|facilities|regions|territories)\b', None)],
}
def is_year(x,raw): return '.' not in raw and 1950<=x<=2035 and ',' not in raw
def mine_counts(text,ctxreq_ok=True):
    out=collections.defaultdict(set)
    for typ,pats in P.items():
        for pat,ctx in pats:
            for m in re.finditer(pat,text):
                n,u=m.group(1),m.group(2)
                x=val(n,u)
                if is_year(x,n) or x<=0 or x>1e7: continue
                if typ=='team_size' and x>500: continue
                if ctx:
                    w=text[max(0,m.start()-60):m.end()+20]
                    if not re.search(ctx,w): continue
                out[typ].add((m.start(),x))
    return out
PCT=r'(\d+(?:\.\d+)?)\s*%'
UP=r'(increas|grew|grow|improv|boost|rais|exceed|gain|uplift|accelerat|expand)'
DN=r'(reduc|decreas|cut|sav|lower|shorten|eliminat|minimiz)'
DOL=r'\$\s*'+NUM
def mine_lc(text):
    out=mine_counts(text)
    for m in re.finditer(PCT,text):
        x=float(m.group(1))
        if x<=0 or x>1000: continue
        w=text[max(0,m.start()-80):m.start()]
        a=text[m.end():m.end()+40]
        if re.search(r'^\s*(of|of the)\s+(time|budget|quota|goal|target|plan)',a) or re.search(r'(quota|goal|target|plan)\s*$',w[-25:]): out['pct_of_quota_or_goal'].add((m.start(),x)); continue
        up=re.search(UP,w[-60:]); dn=re.search(DN,w[-60:])
        if up and not dn: out['pct_increase'].add((m.start(),x))
        elif dn and not up: out['pct_reduction'].add((m.start(),x))
    for m in re.finditer(DOL,text):
        x=val(m.group(1),m.group(2))
        if x<1000: continue
        w=text[max(0,m.start()-70):m.end()+40]
        if re.search(r'(sav|reduc|cut cost|cost reduc)',w): k='usd_savings'
        elif re.search(r'(budget)',w): k='usd_budget'
        elif re.search(r'(pipeline|quota|revenue|sales|book|deal|contract|portfolio|territory|account)',w): k='usd_revenue_quota_pipeline_deal'
        else: k='usd_other'
        out[k].add((m.start(),x))
    return out
def fam_lc(row):
    t=' '.join(row['Resume_str'].split()[:8]).lower(); c=row['Category']
    if re.search(r'partner|alliance|channel',t): return 'partner_alliance_channel'
    if re.search(r'customer success|account manager|account executive|client (relationship|services)|relationship manager',t): return 'account_cs'
    if re.search(r'sales engineer|solutions? (engineer|architect|consultant)|pre-?sales|technical consultant|technical account',t): return 'se_sa_presales'
    if c in ('SALES','BUSINESS-DEVELOPMENT'): return 'sales_bizdev'
    if c=='INFORMATION-TECHNOLOGY': return 'it_tech'
    if c=='ENGINEERING': return 'engineering'
    if c=='CONSULTANT': return 'consultant'
    return 'other'
def fam_atlas(c):
    if c=='Sales': return 'sales_bizdev'
    if c in('Consultant','Business Analyst','PMO','Management','Operations Manager'): return 'consult_mgmt_ba'
    if c in('Information Technology','Network Security Engineer','DevOps','Database'): return 'it_tech'
    if c in('Java Developer','Python Developer','DotNet Developer','React Developer','SQL Developer','ETL Developer','SAP Developer','Web Designing','Blockchain','Testing'): return 'software'
    if c=='Data Science': return 'data_science'
    return 'other'
def q(v):
    v=sorted(v); n=len(v)
    if n<5: return None
    qs=statistics.quantiles(v,n=10,method='inclusive'); q4=statistics.quantiles(v,n=4,method='inclusive')
    return dict(n=n,p10=qs[0],q1=q4[0],med=q4[1],q3=q4[2],p90=qs[8])
res={}
for name,path,textf,famf,minef in [('livecareer',lc_path,lambda r:' '.join(r['Resume_str'].split()).lower(),fam_lc,mine_lc),
                                   ('atlas',atlas_path,lambda r:r['Text'].lower(),lambda r:fam_atlas(r['Category']),mine_counts)]:
    rows=list(csv.DictReader(open(path,encoding='utf-8',errors='replace')))
    seen=set(); agg=collections.defaultdict(lambda:collections.defaultdict(list)); famn=collections.Counter(); has=collections.Counter()
    for r in rows:
        t=textf(r)
        if t[:300] in seen: continue
        seen.add(t[:300]); f=famf(r); famn[f]+=1
        o=minef(t)
        for k,s in o.items():
            vals=[x for _,x in s]
            agg[k][f]+=vals; agg[k]['ALL']+=vals; has[k]+=1
    res[name]={'resumes':sum(famn.values()),'families':dict(famn),'resumes_with_claim':dict(has),
               'stats':{k:{f:q(v) for f,v in d.items() if q(v)} for k,d in agg.items()}}
json.dump(res,sys.stdout,indent=0)
