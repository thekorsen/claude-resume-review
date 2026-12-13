import json,sys,os,re,html,collections,statistics
exec(open(sys.argv[3]).read().split("out=collections")[0])  # reuse defs: jobs, clean, fam, PAT
recs=[]
for co,title,body,url in jobs:
    f=fam(title)
    if not f: continue
    t=clean(body).lower()
    for k,p in PAT.items():
        if k in ('years_exp',): continue
        for m in re.finditer(p,t):
            g=[x for x in m.groups() if x]
            if not g: continue
            snip=t[max(0,m.start()-90):m.end()+50]
            recs.append((k,f,co,title,url,g,snip,t[max(0,m.start()-40):m.end()+20]))
# boilerplate: same core snippet at same company in >=3 postings
c=collections.Counter((r[2],r[7]) for r in recs)
keep=[r for r in recs if c[(r[2],r[7])]<3 and not re.search(r'salary|compensation|base pay|pay range|ote|per year|annual(ly)? base',r[6])]
seen=set(); outp=collections.defaultdict(list)
for r in keep:
    key=(r[0],r[2],r[3],r[7])
    if key in seen: continue
    seen.add(key); outp[(r[0],r[1])].append(r)
want=sys.argv[2].split(',')
for (k,f),rs in sorted(outp.items()):
    if k not in want: continue
    print('=====',k,f,len(rs),'companies',len(set(r[2] for r in rs)))
    for r in rs[:40]: print('  [%s | %s] %s\n     ...%s...'%(r[2],r[3],r[4],r[6]))
