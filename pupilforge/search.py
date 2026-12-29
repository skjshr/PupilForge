"""Multi-frame rain optics optimizer. One raw-light basis per pose, no image files."""
import time
from collections import OrderedDict

import cv2 as cv
import numpy as np
from . import BOULEVARD_LOOK
from .engine import controls as settings, cached

FIT=(1,12,21)
CHECK=(5,6,7,16,17,18)
KEYS=('film','sparkle','reflection','ev','density')
LOW=np.array([.55,.55,.58,-.24,.72])
HIGH=np.array([1.65,1.48,1.58,.38,1.24])
BANDS=(0,24,36,52,80)

def features(raw,step=1):
    totals=np.add.reduceat(raw,np.array(BANDS[:-1]),axis=1,dtype=np.float64) if step==1 else raw.astype(np.float64)
    totals/=(np.diff(BANDS)*2880/step)[None,:,None]
    totals[:,:,1]=np.sqrt(np.maximum(0,totals[:,:,1]-totals[:,:,0]**2))
    return totals

# An authored lighting brief for the demo, not statistics from a third-party image.
# Four bands (sky, city, road, dash): luma, contrast, fraction above 210, reserve.
def reference():
    return np.array([[58,39,.017,0],[83,52,.054,0],[80,50,.024,0],[28,24,.002,0]])

def loss(x,target,base,weights):
    # Robust distances, no reward for matching a clipped billboard in another scene.
    d=(x[:,:,:3]-target[:,:3])/[18.,14.,.035]
    data=(np.log1p(d**2)*[1.,.72,.38]).sum(2)
    guard=np.maximum(x[:,:,3]-base[:,:,3]-.00065,0)*500
    return ((data+guard)*weights).sum(1)/sum(weights)

def command(values,ev):
    a=np.array(values,dtype='f',copy=True)
    a[:,3]=np.exp2(a[:,3]+ev)
    return a

class Search:
    def __init__(self,studio,road,lens=1.,**look):
        self.p=studio
        self.road=road
        self.lens=lens
        self.look=look
        self.materials=studio._look_key(look) if look else ()
        self.curve=np.concatenate((studio.lut,np.arange(256,dtype='f')))
        if studio.kernel:
            from .gpu import Resident
            self.lut=Resident(self.curve)

    def basis(self,n):
        p=self.p
        def build():
            return p.basis(n,self.road,self.lens,**self.look)
        if not p.kernel:
            return build()
        from .gpu import Resident
        key=(n,self.road,self.lens,*self.materials)
        return cached(p.device_bases,key,3,lambda:Resident(build()))

    def evaluate(self,n,values,step=1,fresh=False):
        p=self.p
        opts=command(values,0)
        if not p.kernel:
            return cpu_scores(self.basis(n),opts,step)
        if fresh:
            if step!=1:
                raise ValueError('Retrace uses every pixel')
            scene,params,cells,beads,pool=p.hip_args(n,640,settings(dict(road=self.road,lens=self.lens,**self.look)))
            params[22]=1  # Search always scores display-referred pixels, even for a linear render.
            params=np.concatenate((params,np.arange(256,dtype='f')))
            result=[]
            for offset in range(0,len(opts),48):
                batch=opts[offset:offset+48]
                result.append(p.kernel.run(np.empty((len(batch),80,4),'f'),scene,params,cells,beads,pool,batch,
                                           entry=b'retrace',groups=(80,len(batch))))
            raw=np.concatenate(result)
        else:
            if step not in (1,4,16,64):
                raise ValueError('Unsupported sampling stride')
            groups=80 if step==1 else 4
            raw=p.kernel.run(np.empty((len(opts),groups,4),'f'),self.basis(n),opts,self.lut,
                             np.array([step],'f'),entry=b'metrics',groups=(groups,len(opts)))
        if not np.isfinite(raw).all():
            raise ValueError('Nonfinite search result')
        return features(raw,step)

def cpu_scores(basis,opts,step):
    # Evaluate stratified sensor samples in bounded chunks. The winner is always
    # rendered on a separate set of complete frames before export.
    rng=np.random.default_rng(670)
    result=np.empty((len(opts),4,4),'d')
    per_band=192 if step>1 else 1536
    for j,(a,b) in enumerate(zip(BANDS,BANDS[1:])):
        region=basis[a*8:b*8].reshape(-1,19)
        pix=region[rng.integers(0,len(region),per_band)]
        for idx in range(0,len(opts),128):
            batch=opts[idx:idx+128]
            luma=np.array([.299,.587,.114],'f')
            base=pix[:,:12].reshape(-1,4,3)@luma
            y=base[:,0]+np.einsum('bi,pi->bp',batch[:,:3],base[:,1:])
            fog=batch[:,4:5]*pix[:,15]
            y=(y+np.maximum(y-.075,0)*pix[:,16])*(1-.81*fog)+.069*fog
            y+=(pix[:,12:15]@luma)*(.64*batch[:,4:5])
            y=y*(1+.69*pix[:,17]/(1+15*y))+.0016*pix[:,17]
            y=np.maximum(0,y*batch[:,3:4]*pix[:,18])
            l=np.clip(np.sqrt(y/(y+.38))*1.095-.036,0,1)*255
            result[idx:idx+len(l),j]=np.stack([l.mean(1),l.std(1),(l>=210).mean(1),(l>=250).mean(1)],axis=1)
    return result

def controls(vec,road,lens=None,**look):
    # Keep user-supplied controls identical in proposals, validation and replay.
    result=dict(road=road,**dict(zip(KEYS,vec.tolist())),**look)
    if lens is not None:
        result['lens']=lens
    return result

def candidates(count,seed=8331):
    rng=np.random.default_rng(seed)
    return rng.uniform(LOW,HIGH,(count,5))

def _city_pair(p,n,first,second,fixed):
    # Share geometry, shutter samples and atmosphere for this frame only.
    from . import sensor
    inputs=p.inputs_for(n,1920,**fixed)
    def develop(v):
        rgb,_,lights,_=inputs
        if not p.clear_city:
            # Film, glints and glass reflection can still differ between finalists.
            rgb,lights=p._trace_glass(1920,p._pack_glass(n,1920,v,inputs))
        return sensor.develop(rgb,lights,n,v)
    return develop(first),develop(second)


def optimize(p,values=None,count=512,focus='balanced',scout=False):
    t0=time.perf_counter()
    if type(count)!=int or not 64<=count<=4096:
        raise ValueError('Set count from 64 to 4096')
    opt=p.settings({} if values is None else values)
    if type(scout) is not bool or focus not in ("balanced","glass","road"):
        raise ValueError("Expected scout boolean and balanced, glass or road focus")
    weights={'balanced':[.9,1.1,1.1,.65],'glass':[2,.6,.6,.25],'road':[.5,.8,2,.4]}[focus]
    target=reference()
    fixed={k:opt[k] for k in ('road','lens',*BOULEVARD_LOOK) if k in opt}
    search=Search(p,**fixed)
    seed=np.array([opt[k] for k in KEYS])
    rng=np.random.default_rng(302)
    fit,check=FIT,CHECK
    if p.world:
        shift=p.intro_frames
        fit=(24 if shift else 12,50+shift,108+shift)
        check=tuple(n+shift for n in (65,66,67,136,137,138))
    full_frame=check[4 if p.world else 1]
    for n in fit:
        search.basis(n)
    t1=time.perf_counter()
    def assess(batch,step=16):
        # A clear windshield has no water film, glints or wet-glass reflection.
        # Preserve the user's inactive controls in the shortlist and report.
        if p.clear_city:
            batch[:,:3]=seed[:3]
        results=[search.evaluate(n,batch,step) for n in fit]
        scores=np.stack([loss(x,target,x[:1],weights) for x in results])
        return scores.mean(0)+.20*scores.std(0)+.055*np.mean(((batch-seed)/(HIGH-LOW))**2,axis=1)
    initial=np.vstack((seed,candidates(count//2-1)))
    scores=assess(initial)
    best=initial[np.argsort(scores)[:8]]
    # Reflect refinements into the box instead of clipping whole populations onto a limit.
    unit=(best[np.arange(count-len(initial))%8]-LOW)/(HIGH-LOW)
    fine=LOW+(1-np.abs((unit+rng.normal(0,.085,unit.shape))%2-1))*(HIGH-LOW)
    batch=np.vstack((seed,fine))
    second=assess(batch)
    pool=np.vstack((initial,batch[1:]))
    cost=np.r_[scores,second[1:]]
    fine_order=np.argsort(cost)
    dense=np.r_[0,fine_order[fine_order!=0][:min(48,count-1)]]
    cost[dense]=assess(pool[dense],1)
    order=dense[np.argsort(cost[dense])]
    # Diverse finalists instead of many almost-identical neighbours.
    shortlist=[0]
    for i in order:
        if np.min(np.linalg.norm((pool[shortlist]-pool[i])/(HIGH-LOW),axis=1))>.19:
            shortlist.append(int(i))
        if len(shortlist)==4:
            break
    t2=time.perf_counter()
    # Independently recompute the rays for unseen frame triplets. Quantify loss of
    # detail and added temporal change relative to the same motion at baseline.
    def render(n,vec,full=False):
        return p.render(n,controls(vec,**fixed),1920 if full else 640)

    if scout:
        # This row is a proposal only. Never substitute it for held-out validation.
        best=int(order[0])
        rows=[np.hstack([render(n,v) for n in fit]) for v in (seed,pool[best])]
        return dict(**p.info(),status='unverified',columns=fit,initial=opt,proposal=controls(pool[best],**fixed),
                    count=count,focus=focus,ms=dict(search=round((t2-t1)*1000,2),
                    total=round((time.perf_counter()-t0)*1000,2))),np.vstack(rows)
    def measure(images):
        grey=np.stack([cv.cvtColor(x,cv.COLOR_RGB2GRAY) for x in images])
        stats=[]
        for x in grey:
            stats.append([[s.mean(),s.std(),(s>=210).mean(),(s>=250).mean()]
                          for s in np.split(x,[int(x.shape[0]*i/80) for i in BANDS[1:-1]])])
        edges=np.array([np.mean(np.abs(cv.Sobel(x,cv.CV_32F,1,0))) for x in grey])
        return grey.astype('f'),np.array(stats),edges
    checks=[]
    panels={}
    indices=(0,1,2,4)
    columns=[check[j] for j in indices]
    for i in shortlist:
        imgs=[render(n,pool[i]) for n in check]
        grey,stats,edges=measure(imgs)
        if i==0:
            original,base,detail=grey,stats,edges
        delta=(grey-original).reshape(2,3,*grey.shape[1:])
        pulse=float(np.abs(np.diff(delta,axis=1)).mean())
        edge=float((edges/np.maximum(detail,1e-6)).min())
        clip=float(np.max(stats[:,:,3]-base[:,:,3]))
        risk=float(loss(stats,target,base,weights).mean())
        ok=not checks or (clip<=.0015 and edge>=.90 and pulse<2.3 and risk<checks[0]['validation'])
        if ok:
            panels[i]=[None if check[j]==full_frame else imgs[j] for j in indices]
        checks.append(dict(index=i,fit=round(float(cost[i]),6),validation=risk,edge_ratio=round(edge,4),
                           excess_clip=round(clip,6),extra_change=round(pulse,3),passed=bool(ok)))
    winner=min((x for x in checks if x['passed']),key=lambda x:x['validation'])['index']
    t3=time.perf_counter()
    full_check=None
    if winner and p.world:
        a,b=_city_pair(p,full_frame,opt,p.settings(controls(pool[winner],**fixed)),fixed)
    else:
        a=render(full_frame,seed,True)
        if winner:
            b=render(full_frame,pool[winner],True)
    if winner:
        _,stats,edges=measure([a,b])
        v=loss(stats,target,stats[:1],weights)
        passed=bool(v[1]<=v[0] and edges[1]>=edges[0]*.9 and np.max(stats[1,:,3]-stats[0,:,3])<=.0015)
        full_check=dict(frame=full_frame,tested=winner,loss=v.tolist(),passed=passed)
        if not passed:
            winner=0
        before,after=[cv.resize(im,(360,640),interpolation=cv.INTER_AREA) for im in (a,b if passed else a)]
    else:
        before=after=cv.resize(a,(360,640),interpolation=cv.INTER_AREA)
    # A single proof sheet, top is the starting state, bottom the chosen settings.
    baseline=[before if im is None else im for im in panels[0]]
    selected=[after if im is None else im for im in panels[winner]]
    sheet=np.vstack([np.hstack(baseline),np.hstack(selected)])
    end=time.perf_counter()
    result=dict(**p.info(),status='checked' if winner else 'baseline retained',
                focus=focus,count=count,distinct=len(np.unique(pool,axis=0)),fit_frames=fit,
                reranked=len(dense),screen_stride=16 if p.kernel else None,device_MiB=round(sum(b.nbytes for b in p.device_bases.values())/1048576,2),
                validation_frames=check,columns=columns,checks=checks,full=full_check,
                chosen=winner,options=controls(pool[winner],**fixed),initial=opt,
                ms=dict(prepare=round((t1-t0)*1000,2),search=round((t2-t1)*1000,2),
                        validation=round((t3-t2)*1000,2),total=round((end-t0)*1000,2)))
    return result,sheet
