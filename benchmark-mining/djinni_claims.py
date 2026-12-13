import json,sys,glob,re,collections
D,fam=sys.argv[1],sys.argv[2]
rows=[]
for f in sorted(glob.glob(f"{D}/p_{fam}_*.json")):
    rows+= [r['row'] for r in json.load(open(f)).get('rows',[])]
print("rows",len(rows))
titles=collections.Counter(r['Position'].split('||')[-1].strip().lower() for r in rows)
print(titles.most_common(40))
claim=re.compile(r"\b\d[\d,.]*\s*(\+|%|k|m|mln|million|bn)?\s*(\w+\s){0,3}?(partners?|accounts?|clients?|customers?|people|members?|reports|team|deals?|resellers?|distributors?|integrat\w+|workshops?|webinars?|events?|attendees|countries|markets|users|ARR|MRR|revenue|pipeline|NPS|churn|retention|renewals?)\b",re.I)
money=re.compile(r"[$€]\s?\d|\d\s?(k|m|mln|million)\s?(\$|usd|eur)|\d+\s?%",re.I)
hits=0
for r in rows:
    text="\n".join(str(r.get(k) or '') for k in ('Highlights','Moreinfo','CV'))
    for line in re.split(r"[\r\n]+|(?<=[.;])\s+(?=[A-Z•\-])",text):
        l=line.strip(" -•*\t")
        if 25<len(l)<260 and (claim.search(l) or money.search(l)) and not re.search(r"\b(19|20)\d\d\b|years? of",l):
            hits+=1
            print(f"[{r['Experience Years']}y|{r['Position'][:60]}] {l}")
print("hits",hits,file=sys.stderr)
