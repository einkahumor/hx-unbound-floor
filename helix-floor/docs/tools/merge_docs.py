"""During a merge with conflicts in helix-floor/docs (run in ~/Code/hx-unbound-floor-all; change ROOT for another worktree). Merge docs/ with both sides' file:line references first moved to the merged files' lines."""
import subprocess,sys,re,os,difflib,json,tempfile
ROOT=os.path.expanduser('~/Code/hx-unbound-floor-all'); os.chdir(ROOT)
sys.path.insert(0,'helix-floor/scripts'); import firmware_map as fm
REV={'ours':'HEAD','theirs':'MERGE_HEAD','base':subprocess.check_output(['git','merge-base','HEAD','MERGE_HEAD']).decode().strip()}
def show(rev,p):
    r=subprocess.run(['git','show',f'{rev}:{p}'],capture_output=True); return r.stdout.decode('utf-8','replace').replace('\r\n','\n') if r.returncode==0 else None
now=fm.repo_files(); maps={}; hand=[]
def lm(side,rel):
    k=(side,rel)
    if k not in maps:
        o=show(REV[side],rel)
        if o is None or not os.path.exists(rel): maps[k]=None
        else:
            a=o.split('\n'); b=open(rel,encoding='utf-8',errors='replace').read().replace('\r\n','\n').split('\n'); m={}
            for x,y,n in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
                for i in range(n): m[x+i+1]=y+i+1
            maps[k]=(m,a)
    return maps[k]
def move(side,doc,text):
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',REV[side]]).decode().split('\n')
    def one(mo):
        path=mo['path']; hit=[f for f in files if f==path or f.endswith('/'+path)]
        if path in hit: hit=[path]
        if len(hit)!=1 or hit[0].startswith('helix-floor/docs/'): return mo[0]
        M=lm(side,hit[0])
        if M is None: return mo[0]
        out=[]
        for part in re.split(r'(,\s*)',mo['lines']):
            if not part[:1].isdigit(): out.append(part); continue
            a,_,b=part.partition('-'); a,b=int(a),int(b or a); na,nb=M[0].get(a),M[0].get(b)
            if na is None or nb is None:
                if side!='base': hand.append((side,doc,hit[0],part,M[1][a-1].strip()[:70] if a<=len(M[1]) else '?'))
                out.append(part); continue
            if nb-na!=b-a and side!='base': hand.append((side,doc,hit[0],f'{part} -> {na}-{nb} (grew)',M[1][a-1].strip()[:70]))
            out.append(f'{na}' if a==b else f'{na}-{nb}')
        return f"{path}:{''.join(out)}"
    return fm.CITE_RE.sub(one,text)
docs=[f'helix-floor/docs/{n}' for n in sorted(os.listdir('helix-floor/docs')) if n.endswith('.md') or n=='firmware_map.json']
conf={}
for d in docs:
    t={s:show(REV[s],d) for s in REV}
    if t['ours'] is None or t['theirs'] is None:
        s='ours' if t['theirs'] is None else 'theirs'; new=move(s,d,t[s]); n=0
    else:
        T=tempfile.mkdtemp(); 
        for s in REV: open(f'{T}/{s}','w',encoding='utf-8',newline='\n').write(move(s,d,t[s] or ''))
        r=subprocess.run(['git','merge-file','-p','-L','HEAD','-L','base','-L','upstream/main',f'{T}/ours',f'{T}/base',f'{T}/theirs'],capture_output=True); new=r.stdout.decode(); n=r.returncode
    if n: conf[d]=n
    open(d,'w',encoding='utf-8',newline='\n').write(new)
print('conflicts',conf); print(len(hand),'by hand')
for h in sorted(set(hand)): print(h)
