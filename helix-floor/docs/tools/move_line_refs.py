"""After code lines moved: rewrite the documents' file:line references by what firmware_map.py says; run in the worktree's root, then
firmware_map.py refs --update, doc, check."""
import re,subprocess,glob,collections
for rnd in range(3):
    o=subprocess.run(['.venv/bin/python','helix-floor/scripts/firmware_map.py','refs'],capture_output=True,text=True); t=o.stdout+o.stderr
    m=collections.defaultdict(dict); left=0
    for l in t.splitlines():
        if not l.startswith('PROBLEM'): continue
        a=re.search(r': (helix-floor/\S+?|\S+?):(\d+) read `',l); b=re.search(r'is now at line (\d+)',l)
        if a and b: m[a[1]][a[2]]=b[1]
        else: left+=1; print(l[:260])
    print('moves',sum(map(len,m.values())),'left',left)
    if not m: break
    for f in glob.glob('helix-floor/docs/*.md')+glob.glob('helix-floor/docs/*.json'):
        s=open(f).read(); n=s
        for path,d in m.items():
            short=[path]+[path.split('helix-floor/')[-1], path.split('/')[-1]]
            n=re.sub(r'(?<![\w/.])('+'|'.join(re.escape(x) for x in dict.fromkeys(short))+r'):(\d+)(?!\d)',lambda k:k[1]+':'+d.get(k[2],k[2]),n)
        if n!=s: open(f,'w').write(n)
    subprocess.run(['.venv/bin/python','helix-floor/scripts/firmware_map.py','doc'],capture_output=True)
