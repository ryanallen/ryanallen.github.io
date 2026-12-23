"""Break the code that builds each word from two parts, trying every place each word could be cut, on the graphics card.

    python voynich/tools/parts-search.py FOLDER          FOLDER as in texts_all.py

The code is the one in part-codes.py (Voynich word parts, a letter in each, the writer fitting each part to the one before). Each word is any start for
its first letter and any end for its second, summed over every cut, so the search never has to guess the cut. The writer's habits are known to it (how
much each first sign follows each last sign, across a space and inside a word), so it only has to find what they don't explain. Letters follow each other
as in the language of the Bible, two letters back. On German hidden in pages written each way (10 choices for each letter, the writer with favorites), on
four fifths of the pages: started from the right answer, then 32 blind starts, then 32 that keep the best and shake up the rest 12 times. The score is
how much the letters help guess the words on the pages kept back, in bits a word, and the share of the letters found. Writes meaning/parts-search.tsv.
"""
import collections, importlib, math, pathlib, random, re, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
Q, H = importlib.import_module("part-codes"), importlib.import_module("hidden-letters")
F = Q.F
dev = "cuda"
F=Q.F; dev="cuda"
class Data:
    def __init__(s,P,keep):
        L=[(p,[w for w in l if len(w)>1]) for p,page in enumerate(P) for l in page]; L=[(p,l) for p,l in L if l]
        s.L=L; tr=[l for p,l in L if keep(p)]
        W=collections.Counter(w for l in tr for w in l)
        s.words=sorted({w for _,l in L for w in l}); wi={w:i for i,w in enumerate(s.words)}
        st=sorted({w[:i] for w in s.words for i in range(1,len(w))}); en=sorted({w[i:] for w in s.words for i in range(1,len(w))})
        s.st,s.en=st,en; si={x:i for i,x in enumerate(st)}; ei={x:i for i,x in enumerate(en)}
        signs=sorted({c for w in s.words for c in w}); sg={c:i for i,c in enumerate(signs)}; C=len(signs)+1
        M=max(map(len,s.words))-1
        S_=np.zeros((len(s.words),M),int);E_=S_.copy();O=np.zeros((len(s.words),M),bool)
        for i,w in enumerate(s.words):
            for k in range(1,len(w)): S_[i,k-1],E_[i,k-1],O[i,k-1]=si[w[:k]],ei[w[k:]],True
        def ratio(pairs):
            co=collections.Counter(pairs);a=collections.Counter(x for x,_ in pairs);b=collections.Counter(y for _,y in pairs);n=len(pairs)
            R=np.ones((C,C))
            for x in a:
                for y in b:
                    q=b[y]/n; R[sg[x],sg[y]]=(co[x,y]+2*q)/(a[x]+2)/q
            return R
        ov=ratio([(v[-1],w[0]) for l in tr for v,w in zip(l,l[1:])]); wi_=ratio([(x,y) for l in tr for w in l for x,y in zip(w,w[1:])])
        f1=[sg[x[0]] for x in st]; f2=[sg[x[0]] for x in en]
        t=lambda q,d=torch.float32: torch.tensor(np.asarray(q).tolist(),device=dev,dtype=d)
        s.Fo=t(ov[:,f1]); s.Fi=t(wi_[:,f2])          # C x starts, C x ends
        s.S_,s.E_,s.O=t(S_,torch.long),t(E_,torch.long),t(O,torch.bool)
        s.ls=t([[sg[w[min(k,len(w)-1)-0-0]] if k<len(w) else 0 for k in range(M)] for w in s.words],torch.long)  # last sign of the start cut after k+1 signs is w[k]
        s.first=t([sg[w[0]] for w in s.words],torch.long); s.ov=t(ov); last=[sg[w[-1]] for w in s.words]
        s.fi=torch.gather(t(wi_)[s.ls],2,t([[f2[E_[i,k]] for k in range(M)] for i in range(len(s.words))],torch.long)[...,None])[...,0]*s.O
        def num(k):
            X=[[wi[w] for w in l] for p,l in L if keep(p)==k]; T=max(map(len,X)); x=np.zeros((len(X),T),int);c=np.full((len(X),T),C-1);m=np.zeros((len(X),T),bool)
            for i,l in enumerate(X):
                x[i,:len(l)]=l;m[i,:len(l)]=True;c[i,1:len(l)]=[last[w] for w in l[:-1]]
            return t(x,torch.long),t(c,torch.long),t(m,torch.bool)
        s.train,s.test=num(True),num(False)
def run_(d,xcm,S,A,Bs,Be,want=True):
    x,c,m=xcm; R,K,_=Bs.shape; n,T=x.shape
    Zx=(Bs@d.Fo.T).clamp_min(1e-30); Zy=(Be@d.Fi.T).clamp_min(1e-30)     # R K C
    bs=Bs[:,:,d.S_]; be=Be[:,:,d.E_]*d.fi/Zy[:,:,d.ls]                    # R K W M
    M=torch.einsum("rxwm,rywm->rwxy",bs,be)*A                              # with the move x to y inside the word
    al=[];sc=[];us=[]
    a=None
    for t in range(T):
        u=(S.expand(R,n,K) if t==0 else a@A)
        w=x[:,t]; g=d.ov[c[:,t],d.first[w]]*1.0
        u=u*g[None,:,None]/Zx[:,:,c[:,t]].transpose(1,2)
        q=torch.einsum("rnx,rnxy->rny",u,M[:,w]); z=q.sum(-1,keepdim=True).clamp_min(1e-30)
        on=m[None,:,t,None]; us.append(u); sc.append(torch.where(on,z,torch.ones_like(z))[...,0])
        a=torch.where(on,q/z,a if t else q/z); al.append(a)
    like=torch.stack([s.log2() for s in sc],-1).sum((1,2))
    if not want: return like,None
    W=len(d.words); G=torch.zeros(R,W,K,K,device=dev); nx=torch.zeros(R,Zx.shape[2],K,device=dev)
    b=torch.ones(R,n,K,device=dev); posts=[]
    for t in range(T-1,-1,-1):
        w=x[:,t]; on=m[None,:,t,None]
        J=us[t][...,None]*b[:,:,None,:]*on[...,None]/sc[t][...,None,None]     # over M
        G.index_add_(1,w,J)
        px=(J*M[:,w]).sum(-1); nx.index_add_(1,c[:,t],px)
        if want=="post": posts.append((px,(J*M[:,w]).sum(-2)))
        if t:
            g=d.ov[c[:,t],d.first[w]]
            v=torch.einsum("rnxy,rny->rnx",M[:,w],b)*g[None,:,None]/Zx[:,:,c[:,t]].transpose(1,2)/sc[t][...,None]
            b=torch.where(on,v@A.T,torch.ones_like(b))
    if want=="post": return like,posts[::-1]
    G=G*A
    es=torch.einsum("rwxy,rywm->rxwm",G,be)*bs; ee=torch.einsum("rwxy,rxwm->rywm",G,bs)*be   # expected uses
    Ns=torch.zeros_like(Bs).index_add_(2,d.S_[d.O],es[:,:,d.O]); Ne=torch.zeros_like(Be).index_add_(2,d.E_[d.O],ee[:,:,d.O])
    ny=torch.zeros(R,K,Zy.shape[2],device=dev).index_add_(2,d.ls[d.O],ee[:,:,d.O])
    return like,(Ns,Ne,(nx.transpose(1,2)/Zx)@d.Fo,(ny/Zy)@d.Fi)
def upd(st,b1,b2,pull):
    Ns,Ne,Ds,De=st; f=lambda N,D,b:(lambda q:q/q.sum(-1,keepdim=True))((N+pull*b)/(D+pull).clamp_min(1e-9))
    return f(Ns,Ds,b1),f(Ne,De,b2)
one=lambda *s: torch.ones(*s,device=dev)
def null(d,rounds=60):
    Bs=one(1,1,len(d.st))/len(d.st);Be=one(1,1,len(d.en))/len(d.en); u=1/len(d.st);v=1/len(d.en)
    for _ in range(rounds):
        l,st=run_(d,d.train,one(1),one(1,1),Bs,Be); Bs,Be=upd(st,Bs*0+u,Be*0+v,.1)
    return Bs[0,0],Be[0,0]
def fit(d,S,A,b1,b2,R,seed,rounds=60,start=None,p0=20.,pull=.5,mix=0,shake=.33,say=False):
    g=torch.Generator(device=dev).manual_seed(seed);K=len(S)
    rnd=lambda b:(lambda q:q/q.sum(-1,keepdim=True))(-torch.log(torch.rand(R,K,len(b),device=dev,generator=g).clamp_min(1e-9))*b)
    B=start or (rnd(b1),rnd(b2))
    def go(B,n,p):
        for i in range(n):
            l,st=run_(d,d.train,S,A,*B); B=upd(st,b1,b2,max(pull,p*.92**i))
        return run_(d,d.train,S,A,*B,want=False)[0],B
    l,B=go(B,rounds,p0)
    for r in range(mix):
        top=l.topk(max(1,R//4)).indices.repeat_interleave(4)[:R]; new=(rnd(b1),rnd(b2)); C=[]
        for b,nw in zip(B,new):
            hit=torch.rand(R,1,b.shape[2],device=dev,generator=g)<shake; q=torch.where(hit,nw,b[top]); C.append(q/q.sum(-1,keepdim=True))
        l2,B2=go(tuple(C),rounds//2,2.)
        al=torch.cat([l,l2]);k=al.topk(R).indices;l,B=al[k],tuple(torch.cat([p,q])[k] for p,q in zip(B,B2))
        if say: print("   mix",r,"best",l.max().item(),flush=True)
    return l,B
def report(d,name,S,A,b1,b2,l,B,te=None):
    n1,n0=int(d.train[2].sum()),int(d.test[2].sum()); base=run_(d,d.train,one(1),one(1,1),b1[None,None],b2[None,None],False)[0].item();bt=run_(d,d.test,one(1),one(1,1),b1[None,None],b2[None,None],False)[0].item()
    k=int(l.argmax());b=tuple(q[k:k+1] for q in B);lt,po=run_(d,d.test,S,A,*b,want="post"); f=""
    if te is not None:
        X=torch.stack([p[0] for p in po],2)[0][d.test[2]].argmax(-1).tolist();Y=torch.stack([p[1] for p in po],2)[0][d.test[2]].argmax(-1).tolist()
        f="found %.3f"%H.told([z for q in zip(X,Y) for z in q],te)
    print(name,"train %.4f"%((l[k].item()-base)/n1),"held %.4f"%((lt.item()-bt)/n0),f,flush=True)
    return (lt.item()-bt)/n0
def planted(FO,way,n,lang,lean=True,jumbled=False,W=9000,seed=1):
    T=importlib.import_module("texts_all")
    code=lambda P:[[[tuple(F.CUR.get(u,"*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    V=code(T.pages([l for l in T.copy("ZL") if l["page"] in T.DEV and T.CUR[l["page"]]==way]))
    T.cut.__defaults__=(60000,)
    s=[c for page in T.bible(FO)["Bible, "+lang] for l in page for w in l for c in re.sub(r"[\W\d_]","",w)]
    S,A,letters=H.letters(s[2*W:]); t=s[:2*W]
    if jumbled: random.Random(5).shuffle(t)
    return V,Q.tuned(Q.kit(V),[t[i:i+2] for i in range(0,2*W,2)],n,seed,lean),t,S,A,letters
def lm(s,letters):
    K=len(letters);x=np.array([letters.index(c) for c in s]); u=np.bincount(x,minlength=K)+.5;u=u/u.sum()
    B=np.zeros((K,K));np.add.at(B,(x[:-1],x[1:]),1);B=(B+5*u)/(B.sum(1,keepdims=True)+5)
    T=np.zeros((K,K,K));np.add.at(T,(x[:-2],x[1:-1],x[2:]),1);T=(T+8*B[None])/(T.sum(2,keepdims=True)+8)
    return [torch.tensor(q.tolist(),device=dev,dtype=torch.float32) for q in (u,B,T)]
def pas(d,xcm,LM,Bs,Be,want=True):
    u0,B2,T3=LM; x,c,m=xcm;R,K,_=Bs.shape;n,T=x.shape
    Zx=(Bs@d.Fo.T).clamp_min(1e-30);Zy=(Be@d.Fi.T).clamp_min(1e-30)
    bs=Bs[:,:,d.S_];be=Be[:,:,d.E_]*d.fi/Zy[:,:,d.ls]
    M=torch.einsum("rxwm,rywm->rwxy",bs,be)
    a=None;pre=[];sc=[];gs=[]
    for t in range(T):
        w=x[:,t];g=d.ov[c[:,t],d.first[w]][None,:,None]/Zx[:,:,c[:,t]].transpose(1,2); gs.append(g)
        if t==0: p=(u0*g)[...,None]*B2
        else: p=torch.einsum("rnyx,yxz->rnxz",torch.einsum("rnwy,wyx->rnyx",a,T3)*g[:,:,None,:],T3)
        q=p*M[:,w];z=q.sum((-1,-2)).clamp_min(1e-30);on=m[None,:,t]
        pre.append(p);sc.append(torch.where(on,z,torch.ones_like(z)))
        q=q/z[...,None,None];a=q if t==0 else torch.where(on[...,None,None],q,a)
    like=torch.stack([s.log2() for s in sc],-1).sum((1,2))
    if not want: return like,None
    G=torch.zeros(R,len(d.words),K,K,device=dev);nx=torch.zeros(R,Zx.shape[2],K,device=dev);b=torch.ones(R,n,K,K,device=dev);posts=[]
    for t in range(T-1,-1,-1):
        w=x[:,t];on=m[None,:,t,None,None];J=pre[t]*b*on/sc[t][...,None,None];G.index_add_(1,w,J);J=J*M[:,w];nx.index_add_(1,c[:,t],J.sum(-1))
        if want=="post": posts.append((J.sum(-1),J.sum(-2)))
        if t:
            h=torch.einsum("yxz,rnxz->rnyx",T3,M[:,w]*b)*gs[t][:,:,None,:]/sc[t][...,None,None]
            b=torch.where(on,torch.einsum("wyx,rnyx->rnwy",T3,h),torch.ones_like(b))
    if want=="post": return like,posts[::-1]
    es=torch.einsum("rwxy,rywm->rxwm",G,be)*bs;ee=torch.einsum("rwxy,rxwm->rywm",G,bs)*be
    Ns=torch.zeros_like(Bs).index_add_(2,d.S_[d.O],es[:,:,d.O]);Ne=torch.zeros_like(Be).index_add_(2,d.E_[d.O],ee[:,:,d.O])
    ny=torch.zeros(R,K,Zy.shape[2],device=dev).index_add_(2,d.ls[d.O],ee[:,:,d.O])
    return like,(Ns,Ne,(nx.transpose(1,2)/Zx)@d.Fo,(ny/Zy)@d.Fi)
def upx(st,b1,b2,pull,sharp):
    out=[]
    for N,D,b in ((st[0],st[2],b1),(st[1],st[3],b2)):
        r=(N+1e-4*pull*b);r=r/r.sum(1,keepdim=True).clamp_min(1e-30);r=r**sharp;r=r/r.sum(1,keepdim=True).clamp_min(1e-30)
        q=(N.sum(1,keepdim=True)*r+pull*b)/(D+pull).clamp_min(1e-9);out.append(q/q.sum(-1,keepdim=True).clamp_min(1e-30))
    return tuple(out)
def fitx(d,LM,b1,b2,R,seed,rounds=60,start=None,pull=5.,top=3.,mix=0,shake=.3,p0=60.,keepf=4,say=None):
    g=torch.Generator(device=dev).manual_seed(seed);K=len(LM[0])
    rnd=lambda b:(lambda q:q/q.sum(-1,keepdim=True))(-torch.log(torch.rand(R,K,len(b),device=dev,generator=g).clamp_min(1e-9))*b)
    B=start or (rnd(b1),rnd(b2))
    def go(B,n,p,s0):
        for i in range(n):
            f=min(1,i/(n*.75));l,st=pas(d,d.train,LM,*B);B=upx(st,b1,b2,max(pull,p*.92**i),s0+(top-s0)*f)
        return pas(d,d.train,LM,*B,want=False)[0],B
    l,B=go(B,rounds,p0,1.)
    for r in range(mix):
        tp=l.topk(max(1,R//keepf)).indices.repeat_interleave(keepf)[:R];new=(rnd(b1),rnd(b2));C=[]
        for b,nw in zip(B,new):
            hit=torch.rand(R,1,b.shape[2],device=dev,generator=g)<shake;q=torch.where(hit,nw,b[tp]);C.append(q/q.sum(-1,keepdim=True))
        l2,B2=go(tuple(C),rounds//2,pull,1.5);al=torch.cat([l,l2]);k=al.topk(R).indices;l,B=al[k],tuple(torch.cat([p,q])[k] for p,q in zip(B,B2))
        if say: say(r,l,B)
    return l,B
def null3(d):
    LM=[one(1),one(1,1),one(1,1,1)]; Bs=one(1,1,len(d.st))/len(d.st);Be=one(1,1,len(d.en))/len(d.en);u,v=Bs[0,0],Be[0,0]
    for _ in range(60):
        l,st=pas(d,d.train,LM,Bs,Be);Bs,Be=upd(st,u,v,.1)
    return Bs[0,0],Be[0,0]
def rep(d,name,LM,b1,b2,l,B,te=None):
    L1=[one(1),one(1,1),one(1,1,1)];n1,n0=int(d.train[2].sum()),int(d.test[2].sum());base=pas(d,d.train,L1,b1[None,None],b2[None,None],False)[0].item();bt=pas(d,d.test,L1,b1[None,None],b2[None,None],False)[0].item()
    k=int(l.argmax());b=tuple(q[k:k+1] for q in B);lt,po=pas(d,d.test,LM,*b,want="post");f=None
    if te is not None:
        X=torch.stack([p[0] for p in po],2)[0][d.test[2]].argmax(-1).tolist();Y=torch.stack([p[1] for p in po],2)[0][d.test[2]].argmax(-1).tolist()
        ans=[z for q in zip(X,Y) for z in q]; f=H.told(ans,te)
    out=((l[k].item()-base)/n1,(lt.item()-bt)/n0,f);print(name,"train %.4f held %.4f"%out[:2],"found %.3f"%f if f is not None else "",flush=True);return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    FO, rows = sys.argv[1], []
    T = importlib.import_module("texts_all")
    for way, said in (("B", "second way"), ("A", "first way")):
        V, P, key, _, _, _ = planted(FO, way, 10, "German")
        s = [c for page in T.bible(FO)["Bible, German"] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][18000:]
        letters = sorted(set(s) | set(key))
        LM, keep = lm(s, letters), lambda p: p % 5 != 0
        d, i, tr, te = Data(P, keep), 0, [], []
        for p, l in d.L:
            (tr if keep(p) else te).extend(key[i:i + 2 * len(l)])
            i += 2 * len(l)
        b1, b2 = null3(d)
        K, (x, c, m) = len(letters), d.train
        kx = torch.tensor([letters.index(z) for z in tr], device=dev).view(-1, 2)
        G = torch.zeros(len(d.words), K, K, device=dev)
        G.view(-1).index_add_(0, (x[m] * K + kx[:, 0]) * K + kx[:, 1], torch.ones(len(kx), device=dev))
        Bs, Be = torch.zeros(1, K, len(d.st), device=dev), torch.zeros(1, K, len(d.en), device=dev)
        for q in range(d.S_.shape[1]):
            o = d.O[:, q]
            wt = (b1[d.S_[o, q]] * b2[d.E_[o, q]])[:, None]
            Bs[0].index_add_(1, d.S_[o, q], (G.sum(2)[o] * wt).T)
            Be[0].index_add_(1, d.E_[o, q], (G.sum(1)[o] * wt).T)
        truth = tuple(.95 * q / q.sum(-1, keepdim=True).clamp_min(1e-30) + .05 * b for q, b in ((Bs, b1), (Be, b2)))
        for name, args in (("started from the right answer", dict(R=1, start=truth, p0=5.)), ("32 blind starts", dict(R=32)), ("32 blind starts, shaken up 12 times", dict(R=32, mix=12))):
            l, B = fitx(d, LM, b1, b2, seed=1, pull=5., top=3., **args)
            train, held, found = rep(d, f"{said}: {name}", LM, b1, b2, l, B, te)
            rows.append((said, name, f"{train:.3f}", f"{held:.3f}", f"{found:.3f}"))
    (grid.ROOT / "meaning/parts-search.tsv").write_text("# written by tools/parts-search.py\n" + "\n".join("\t".join(q) for q in [("way", "search", "learning_pages", "pages_kept_back", "found"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
