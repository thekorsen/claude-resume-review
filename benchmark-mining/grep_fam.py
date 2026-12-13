import sys,re,collections
exec(open(sys.argv[3]).read().split("out=collections")[0])
fams=sys.argv[4].split(','); pat=re.compile(sys.argv[2]); seen=set(); n=0
for co,title,body,url in jobs:
    if fam(title) not in fams: continue
    t=clean(body).lower()
    for m in pat.finditer(t):
        s=t[max(0,m.start()-100):m.end()+80]
        k=(co,t[max(0,m.start()-30):m.end()+10])
        if k in seen: continue
        seen.add(k); n+=1
        if n<=int(sys.argv[5]): print('[%s | %s] %s\n   ...%s...'%(co,title,url,s))
print('total',n)
