import sys,re,collections,statistics
exec(open(sys.argv[2]).read().split("out=collections")[0])
tv=collections.defaultdict(dict); yr=collections.defaultdict(dict)
for co,title,body,url in jobs:
    f=fam(title)
    if not f: continue
    t=clean(body).lower()
    m=re.search(PAT['travel_pct'],t)
    if m:
        g=[x for x in m.groups() if x]; tv[f][(co,title)]=float(g[0])
    ys=[float(x) for x in re.findall(r'(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?years?(?:\s+of)?[^.]{0,40}?experience',t) if float(x)<=25]
    if ys: yr[f][(co,title)]=max(ys)
def q(v):
    v=sorted(v); q4=statistics.quantiles(v,n=4,method='inclusive'); return 'n=%d q1=%g med=%g q3=%g'%(len(v),*q4)
for f in tv: print('travel',f,q(list(tv[f].values())),'companies',len(set(c for c,_ in tv[f])))
for f in yr: print('years(max stated per posting)',f,q(list(yr[f].values())),'companies',len(set(c for c,_ in yr[f])))
