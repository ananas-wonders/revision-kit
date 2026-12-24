"""LibreOffice mis-renders VML relative-moveto ('t'). Rewrite every VML path so 't dx,dy'
becomes an absolute 'm x,y'.  usage: fixvml.py in.docx out.docx"""
import re,sys,zipfile
def fix_path(p):
    toks=re.findall(r'[a-z]+|-?\d+|,',p)
    out=[];cx=cy=0;sx=sy=0;i=0
    # group: command letters followed by numbers (empty between commas => 0)
    cmd=None;nums=[]
    seq=[]
    for t in toks:
        if re.fullmatch(r'[a-z]+',t):
            if cmd is not None: seq.append((cmd,nums))
            cmd=t;nums=[];last=','
        elif t==',':
            if last==',': nums.append(0)
            last=','
        else: nums.append(int(t)); last='n'
    if cmd is not None: seq.append((cmd,nums))
    res=[]
    for c,n in seq:
        if c=='m' and len(n)>=2: cx,cy=n[0],n[1]; res.append(f'm{cx},{cy}')
        elif c=='t':
            if len(n)%2: n=n+[0]
            dx,dy=n[0],n[1]; cx+=dx;cy+=dy; res.append(f'm{cx},{cy}')
        elif c=='l':
            if len(n)%2: n=n+[0]
            res.append('l'+','.join(map(str,n))); cx,cy=n[-2],n[-1]
        elif c=='r':
            if len(n)%2: n=n+[0]
            pts=[]
            for k in range(0,len(n),2): cx+=n[k];cy+=n[k+1];pts+= [cx,cy]
            res.append('l'+','.join(map(str,pts)))
        elif c=='c':
            res.append('c'+','.join(map(str,n))); cx,cy=n[-2],n[-1]
        elif c=='v':
            pts=[];bx,by=cx,cy
            for k in range(0,len(n),6):
                trip=n[k:k+6]; pts+=[bx+trip[0],by+trip[1],bx+trip[2],by+trip[3],bx+trip[4],by+trip[5]]; bx,by=pts[-2],pts[-1]
            res.append('c'+','.join(map(str,pts))); cx,cy=bx,by
        else:
            res.append(c+','.join(map(str,n)))
    return ''.join(res)
def main(a,b):
    zi=zipfile.ZipFile(a); zo=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED); n=0
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename=='word/document.xml':
            s=d.decode('utf8')
            def rep(m):
                nonlocal n
                p=m.group(2)
                if re.search(r'[tv]',re.sub(r'[^a-z]','',p)): n+=1; return m.group(1)+fix_path(p)+m.group(3)
                return m.group(0)
            s=re.sub(r'(\spath=")([^"]*)(")',rep,s); d=s.encode('utf8')
        zo.writestr(it,d)
    zo.close(); print('paths fixed',n)
main(*sys.argv[1:3])
