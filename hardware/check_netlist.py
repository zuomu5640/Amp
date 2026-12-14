"""回路図から書き出したネットリスト（kicadsexpr）と gen_sch.py が書いた intended_nets.json を照合する。
使い方: python -I -X utf8 check_netlist.py amp.net intended_nets.json
- 意図した 1 つのネットが図面上で分かれていないか（分裂）
- 意図した別々のネットが図面上でつながっていないか（短絡）
- 未接続であるべきピンが何かにつながっていないか"""
import re,sys,json,collections
s=open(sys.argv[1],encoding='utf-8').read()
want=json.load(open(sys.argv[2],encoding='utf-8'))
got={}
for m in re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)(.*?)\n\t\t\)',s,re.S):
    for r,p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)',m.group(2)):
        got[f"{r}:{p}"]=m.group(1).lstrip('/')
bad=[];w2g=collections.defaultdict(set);g2w=collections.defaultdict(set)
for k,n in want.items():
    if k.startswith('#'): continue
    if n is None:
        if k in got and not got[k].startswith('unconnected'): bad.append(('NC だが接続',k,got[k]))
        continue
    if k not in got: bad.append(('未接続',k,n)); continue
    w2g[n].add(got[k]); g2w[got[k]].add(n)
bad+=[('分裂',n,g) for n,g in w2g.items() if len(g)>1]+[('短絡',g,w) for g,w in g2w.items() if len(w)>1]
print('pins',len([k for k in want if not k.startswith('#')]),'netlist',len(got),'problems',len(bad)); [print(b) for b in bad[:30]]
