"""Triangle soup construction, shading normals and a balanced per-model BVH."""
from math import cos, sin, pi
from functools import lru_cache
import numpy as np


@lru_cache(maxsize=32)
def _ring(sides):
    """Cache directions and triangle indices, independent of radius or orientation."""
    t=np.arange(sides)[:,None]*(2*pi/sides)
    faces=[]
    normals=[]
    for j in range(sides):
        i=(j-1)%sides
        # Smooth sides followed by a flat triangle on each cap.
        faces.extend(((i,j,j+sides),(i,j+sides,i+sides),
                      (-2,j,i),(-1,i+sides,j+sides)))
        normals.extend(((i,j,j),(i,j,i)))
    keys=np.asarray([4*j+d for j in range(sides) for d in (0,1)])
    return np.cos(t),np.sin(t),np.asarray(faces),np.asarray(normals),keys


@lru_cache(maxsize=32)
def _sphere(segments,rings):
    lat=np.linspace(-pi/2,pi/2,rings+1)[:,None]
    lon=np.arange(segments)[None,:]*(2*pi/segments)
    s=np.stack([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon),
                np.sin(lat)+lon*0],axis=-1)
    faces=[]
    for j in range(rings):
        for i in range(segments):
            a=j*segments+(i-1)%segments
            b=j*segments+i
            faces.extend(((a,b,b+segments),(a,b+segments,a+segments)))
    return s.reshape(-1,3),np.asarray(faces)


def _cross(axis,up):
    # Scalar 3-vectors avoid the per-call axis handling in np.cross.
    x,y,z=axis
    i,j,k=up
    return np.array([y*k-z*j,z*i-x*k,x*j-y*i])


class Mesh:
    def __init__(self):
        self.materials=[]
        self.points=[]
        self.indices=[]
        self.normals={}
        self.panels={}
        self.rotors={}
        self.occupied_rooms=False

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
        if normals is not None:
            key=len(self.points)
            i,j,k,l=normals
            self.normals[key]=(i,j,k)
            self.normals[key+1]=(i,k,l)
        self.points.extend(((a,b,c),(a,c,d)))
        self.indices.extend((mat,mat))

    def panel(self,a,b,c,d,mat):
        w,h=np.linalg.norm(np.asarray([b,d])-a,axis=1)
        key=len(self.points)
        self.panels[key]=(1,w,h,key)
        self.panels[key+1]=(2,w,h,key)
        self.quad(a,b,c,d,mat)

    def box(self,center,size,mat,yaw=0):
        co,si=cos(yaw),sin(yaw)
        cx,cy,cz=center
        u,v,w=(x*.5 for x in size)
        a,b,c,d,e,f,g,h=[(cx+x*co-y*si,cy+x*si+y*co,cz+z) for z in (-w,w)
                         for x,y in ((-u,-v),(u,-v),(u,v),(-u,v))]
        self.points.extend(((a,d,c),(a,c,b),(e,f,g),(e,g,h),
                            (a,b,f),(a,f,e),(b,c,g),(b,g,f),
                            (c,d,h),(c,h,g),(d,a,e),(d,e,h)))
        self.indices.extend([mat]*12)

    def tube(self,a,b,r,mat,sides=10):
        axis=np.subtract(b,a)
        length=np.linalg.norm(axis)
        if length<1e-7:
            return
        axis=(axis/length).astype(np.float64,copy=False)
        u=_cross(axis,(0,1,0) if abs(axis[2])>.8 else (0,0,1))
        u/=np.linalg.norm(u)
        v=_cross(axis,u)
        co,si,faces,normal_ids,keys=_ring(sides)
        n=u*co+v*si
        radial=n*r
        verts=np.concatenate((a+radial,b+radial,[a,b]))
        self.normals.update(zip((keys+len(self.points)).tolist(),n[normal_ids]))
        self.points.extend(verts[faces])
        self.indices.extend([mat]*len(faces))

    def ball(self,center,radii,mat,segments=16,rings=8):
        s,faces=_sphere(segments,rings)
        p=s*radii+center
        n=s/radii
        n/=np.linalg.norm(n,axis=-1,keepdims=True)
        start=len(self.points)
        self.normals.update(zip(range(start,start+len(faces)),n[faces]))
        self.points.extend(p[faces])
        self.indices.extend([mat]*len(faces))

    def spin(self,start,axle,height):
        """Split off the last faces as an assembly around a local X axle."""
        wheel=self.rotors.setdefault((axle,height),Mesh())
        wheel.materials=self.materials
        if start>=len(self.points):
            return
        offset=np.array([0,axle,height])
        base=len(wheel.points)
        wheel.points.extend(np.asarray(self.points[start:])-offset)
        wheel.indices.extend(self.indices[start:])
        for i in range(start,len(self.points)):
            if i in self.normals:
                wheel.normals[base+i-start]=self.normals.pop(i)
        del self.points[start:]
        del self.indices[start:]

    def _records(self):
        p=np.asarray(self.points,dtype='f')
        edges=p[:,1:]-p[:,:1]
        face=np.cross(edges[:,0],edges[:,1])
        size=np.linalg.norm(face,axis=1)
        t=np.zeros((len(p),24),'f')
        t[:,:3]=p[:,0]
        t[:,3:9]=edges.reshape(-1,6)
        face/=np.maximum(size,1e-16)[:,None]
        t[:,9:18].reshape(-1,3,3)[:]=face[:,None,:]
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
        return p,t,mats,valid

    def pack(self, *, spatial=False):
        p,t,mats,valid=self._records()
        if valid.all():
            nodes,order=bvh(p,spatial)
        else:
            keep=np.flatnonzero(valid)
            nodes,order=bvh(p[keep],spatial)
            order=keep[order]
        return nodes,t[order],mats

    def pack_motion(self, target, *following):
        """Two endpoints for a grip, or three or more poses in a repeating gait."""
        start,base,mats,valid=self._records()
        lo,hi=start.min(axis=1),start.max(axis=1)
        records=[base]
        for pose in (target,*following):
            end,other,finish,valid_end=pose._records()
            if (start.shape!=end.shape or not np.array_equal(base[:,18:],other[:,18:])
                    or not np.array_equal(mats,finish)):
                raise ValueError("Motion requires matching triangles, materials and panel mapping")
            valid |= valid_end
            lo=np.minimum(lo,end.min(axis=1))
            hi=np.maximum(hi,end.max(axis=1))
            records.append(other)
        # The same leaf encloses the whole path, including the closing
        # interval. Update only the packed face rows, never the tree.
        nodes,order=bvh(np.stack((lo[valid],hi[valid],lo[valid]),axis=1))
        order=np.flatnonzero(valid)[order]
        packed=[frame[order] for frame in records]
        return (nodes,packed[0],mats),PoseBlend(packed)


class PoseBlend:
    """A single resident face range shared by all rays and shader variants."""
    def __init__(self,keys):
        moving=np.flatnonzero(np.logical_or.reduce([(key!=keys[0]).any(axis=1) for key in keys[1:]]))
        if not len(moving):
            raise ValueError("The poses are identical")
        self.start=int(moving[0])
        active=slice(self.start,int(moving[-1])+1)
        self.keys=[key[active].copy() for key in keys]
        self.work=np.empty_like(self.keys[0])
        self.weight=0.

    def apply(self,faces,offset,weight):
        count=len(self.keys)
        if count==2 and not 0<=weight<=1:
            raise ValueError("Pose weight must be in [0, 1]")
        weight=weight%count
        if weight==self.weight:
            return
        i=int(weight)
        src=self.keys[i]
        np.subtract(self.keys[(i+1)%count],src,out=self.work)
        np.multiply(self.work,weight-i,out=self.work)
        np.add(src,self.work,out=self.work)
        row=offset+self.start
        if isinstance(faces,np.ndarray):
            faces[row:row+len(self.work)]=self.work
        else:
            faces.write_rows(row,self.work)
        self.weight=weight


def bvh(points,spatial=False):
    """Stable median splits, optionally minimizing child area on static street meshes."""
    if spatial and len(points)>=4096:
        # The three axis candidates are independent. Reuse the workers
        # across tree levels, and avoid thread overhead on small models.
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=3) as workers:
            return _bvh(points,spatial,workers.map)
    return _bvh(points,spatial)


def _bvh(points,spatial,dispatch=map):
    a,b,c=points.transpose(1,0,2)
    lo=np.minimum(np.minimum(a,b),c)
    hi=np.maximum(np.maximum(a,b),c)
    # One contiguous row per axis for the per-cluster min/max reductions.
    center=((lo+hi)*.5).T.copy()
    n=len(points)
    leaves=1<<max(0,(n-1).bit_length()-2)
    nodes=np.zeros((2*leaves,8),'f')
    order=np.arange(n)
    offsets=np.array([0,n])
    k=1
    while k<leaves:
        # Median splits make rows differ by at most one triangle. Pad the
        # short rows for a stable sort within each cluster, never across it.
        width=(n+k-1)//k
        slots=offsets[:-1,None]+np.arange(width)
        pad=slots>=offsets[1:,None]
        slots[pad]-=1
        ids=order[slots]
        pos=center.take(ids,axis=1)
        axis=(pos.max(2)-pos.min(2)).argmax(0)
        rows=np.arange(k)
        halves=np.empty(2*k+1,dtype=offsets.dtype)
        halves[::2]=offsets
        halves[1::2]=(offsets[:-1]+offsets[1:])//2

        def rank(direction):
            key=pos[direction,rows]
            key[pad]=np.inf
            return ids[rows[:,None],key.argsort(axis=1,kind='stable')]

        if spatial:
            # Long thin rails and opposite facades can straddle a ray
            # even in the longest-axis split. Test all three medians and
            # keep the same balanced tree layout and maximum stack depth.
            counts=np.diff(halves)
            best=np.full(k,np.inf)
            chosen=np.empty_like(ids)

            def candidate(shift):
                ranked=rank((axis+shift)%3)
                valid=ranked[~pad]
                extent=np.maximum.reduceat(hi.take(valid,axis=0),halves[:-1])
                extent-=np.minimum.reduceat(lo.take(valid,axis=0),halves[:-1])
                x,y,z=extent.T
                cost=((x*y+y*z+x*z)*counts).reshape(k,2).sum(1)
                return ranked,cost

            # Both map variants preserve axis order, including cost ties.
            for ranked,cost in dispatch(candidate,range(3)):
                take=cost<best
                chosen[take]=ranked[take]
                best[take]=cost[take]
            order=chosen[~pad]
        else:
            order=rank(axis)[~pad]
        offsets=halves
        k*=2
    offsets=offsets[:-1]
    # Index zero precedes the root. Its first field is the leaf threshold
    # for this complete binary tree, independent of the mesh's base offset.
    nodes[0,0]=k
    nodes[k:,:3]=np.minimum.reduceat(lo[order],offsets)-.00005
    nodes[k:,3:6]=np.maximum.reduceat(hi[order],offsets)+.00005
    nodes[k:,6]=offsets
    nodes[k:,7]=np.diff(np.r_[offsets,n])
    while k>1:
        a,b=nodes[k:2*k:2],nodes[k+1:2*k:2]
        nodes[k//2:k,:3]=np.minimum(a[:,:3],b[:,:3])
        nodes[k//2:k,3:6]=np.maximum(a[:,3:6],b[:,3:6])
        k//=2
    return nodes,order
