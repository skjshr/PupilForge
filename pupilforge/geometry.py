"""Triangle soup construction, shading normals and a balanced per-model BVH."""
from math import cos, sin, pi
import numpy as np


class Mesh:
    def __init__(self):
        self.materials=[]
        self.points=[]
        self.indices=[]
        self.normals={}
        self.panels={}
        self.rotors={}

    def mat(self,color,rough=.5,metal=0.,emit=(0,0,0),kind=0):
        i=len(self.materials)
        self.materials.append((*color,rough,*emit,metal,kind))
        return i

    def tri(self,a,b,c,mat,normals=None):
        if normals is not None:
            self.normals[len(self.points)]=normals
        self.points.append((a,b,c))
        self.indices.append(mat)

    def quad(self,a,b,c,d,mat,normals=None):
        if normals is None:
            self.tri(a,b,c,mat)
            self.tri(a,c,d,mat)
        else:
            i,j,k,l=normals
            self.tri(a,b,c,mat,(i,j,k))
            self.tri(a,c,d,mat,(i,k,l))

    def panel(self,a,b,c,d,mat):
        w,h=np.linalg.norm(np.asarray([b,d])-a,axis=1)
        key=len(self.points)
        self.panels[key]=(1,w,h,key)
        self.panels[key+1]=(2,w,h,key)
        self.quad(a,b,c,d,mat)

    def box(self,center,size,mat,yaw=0):
        co,si=cos(yaw),sin(yaw)
        a,b,c=center
        u,v,w=(x*.5 for x in size)
        p=[(a+x*co-y*si,b+x*si+y*co,c+z) for z in (-w,w)
           for x,y in ((-u,-v),(u,-v),(u,v),(-u,v))]
        for i,j,k,l in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.quad(p[i],p[j],p[k],p[l],mat)

    def tube(self,a,b,r,mat,sides=10):
        axis=np.subtract(b,a)
        length=np.linalg.norm(axis)
        if length<1e-7:
            return
        axis=axis/length
        u=np.cross(axis,(0,1,0) if abs(axis[2])>.8 else (0,0,1))
        u/=np.linalg.norm(u)
        v=np.cross(axis,u)
        t=np.arange(sides)[:,None]*(2*pi/sides)
        n=u*np.cos(t)+v*np.sin(t)
        p,q=a+n*r,b+n*r
        for j in range(sides):
            i=j-1
            self.quad(p[i],p[j],q[j],q[i],mat,(n[i],n[j],n[j],n[i]))
            self.tri(a,p[j],p[i],mat)
            self.tri(b,q[i],q[j],mat)

    def ball(self,center,radii,mat,segments=16,rings=8):
        lat=np.linspace(-pi/2,pi/2,rings+1)[:,None]
        lon=np.arange(segments)[None,:]*(2*pi/segments)
        s=np.stack([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon),
                    np.sin(lat)+lon*0],axis=-1)
        p=s*radii+center
        n=s/radii
        n/=np.linalg.norm(n,axis=-1,keepdims=True)
        for j in range(1,rings+1):
            for i in range(segments):
                self.quad(p[j-1,i-1],p[j-1,i],p[j,i],p[j,i-1],mat,
                          (n[j-1,i-1],n[j-1,i],n[j,i],n[j,i-1]))

    def spin(self,start,axle,height):
        """Split off the last faces as an assembly around a local X axle."""
        wheel=self.rotors.setdefault((axle,height),Mesh())
        wheel.materials=self.materials
        offset=np.array([0,axle,height])
        for i in range(start,len(self.points)):
            wheel.tri(*(self.points[i]-offset),self.indices[i],self.normals.pop(i,None))
        self.points=self.points[:start]
        self.indices=self.indices[:start]

    def pack(self):
        p=np.asarray(self.points,dtype='f')
        face=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        size=np.linalg.norm(face,axis=1)
        t=np.zeros((len(p),24),'f')
        t[:,:3]=p[:,0]
        t[:,3:9]=(p[:,1:]-p[:,:1]).reshape(-1,6)
        t[:,9:18]=np.tile(face/np.maximum(size,1e-16)[:,None],(1,3))
        if self.normals:
            t[list(self.normals),9:18]=np.asarray(list(self.normals.values())).reshape(-1,9)
        t[:,18]=self.indices
        if self.panels:
            t[list(self.panels),19:23]=list(self.panels.values())
        valid=size>1e-12
        mats=np.asarray(self.materials,'f')
        if not np.isfinite(t).all() or not np.isfinite(mats).all():
            raise ValueError("Nonfinite geometry or material")
        if min(self.indices)<0 or max(self.indices)>=len(mats):
            raise ValueError("Invalid material index")
        nodes,order=bvh(p[valid])
        return nodes,t[valid][order],mats


def bvh(points):
    """Median-split across each cluster's longest centroid dimension, 2–4 faces/leaf."""
    center=(points.min(1)+points.max(1))*.5
    n=len(points)
    leaves=1<<max(0,(n-1).bit_length()-2)
    nodes=np.zeros((2*leaves,8),'f')
    order=np.arange(n)
    group=np.zeros(n,dtype='i')
    k=1
    while k<leaves:
        offsets=np.r_[0,np.flatnonzero(np.diff(group))+1]
        pos=center[order]
        span=np.maximum.reduceat(pos,offsets)-np.minimum.reduceat(pos,offsets)
        coord=pos[np.arange(n),span.argmax(1)[group]]
        order=order[np.lexsort((coord,group))]
        mids=(offsets+np.r_[offsets[1:],n])//2
        group=2*group+(np.arange(n)>=mids[group])
        k*=2
    offsets=np.r_[0,np.flatnonzero(np.diff(group))+1]
    p=points[order]
    nodes[k:,:3]=np.minimum.reduceat(p.min(1),offsets)-.00005
    nodes[k:,3:6]=np.maximum.reduceat(p.max(1),offsets)+.00005
    nodes[k:,6]=offsets
    nodes[k:,7]=np.diff(np.r_[offsets,n])
    while k>1:
        a,b=nodes[k:2*k:2],nodes[k+1:2*k:2]
        nodes[k//2:k,:3]=np.minimum(a[:,:3],b[:,:3])
        nodes[k//2:k,3:6]=np.maximum(a[:,3:6],b[:,3:6])
        k//=2
    return nodes,order
