import csv,sys,collections
csv.field_size_limit(10**9)
for p in sys.argv[1:]:
    with open(p,newline='',encoding='utf-8',errors='replace') as f:
        r=csv.DictReader(f); rows=list(r)
    print(p, len(rows), r.fieldnames)
    c=collections.Counter(x['Category'] for x in rows); print(c.most_common())
