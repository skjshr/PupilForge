"""Bounded visual hull refinement of a rigid box from training silhouettes.

Sweep star-shaped sections along the longest local axis. Their centres,
unobserved sides and end planes use the fitted box as a geometric prior.
This is a closed volume estimate, not recovery of the hidden surface.
"""
import cv2 as cv
import numpy as np

from .shapes import _grid


def _sections(axis):
    # Six samples per edge include all corners. A cyclic permutation keeps
    # counterclockwise winding when viewed from the positive sweep axis.
    edge = np.linspace(-1.,1.,6,endpoint=False)
    line = np.ones_like(edge)
    rim = np.column_stack((np.r_[line,-edge,-line,edge],
                           np.r_[edge,line,-edge,-line],np.zeros(24)))
    centre = np.zeros((21,1,3))
    centre[:,0,2] = np.linspace(-1.,1.,len(centre))
    return np.roll(centre,axis+1,axis=-1),np.roll(rim,axis+1,axis=-1)


def _support(shot,slot,frames,targets,points):
    votes = np.zeros(len(points),np.float32)
    views = []
    for frame,target in zip(frames,targets):
        # Reject edge truncation and masks too small for reliable carving.
        if (not isinstance(target,np.ndarray) or target.ndim!=2 or target.dtype!=np.bool_
                or not target.size or min(target.shape)<8 or max(target.shape)>=32767):
            continue
        h,w = target.shape
        x,y,r,s = cv.boundingRect(target.view("u1"))
        if min(r,s)<12 or not x or not y or x+r==w or y+s==h:
            continue
        pose = shot.poses[frame-1,slot].astype(float)
        camera = shot.cameras[frame-1].astype(float)
        axes = pose[6:15].reshape(3,3)
        eye = (camera[3:6]-pose[3:6]) @ axes
        rays = (points*pose[18]-eye) @ (axes.T @ camera[6:15].reshape(3,3).T)
        if rays[:,2].min()<=1.e-6 or np.linalg.norm(eye)<1.e-6:
            continue
        uv = rays[:,:2]*((camera[15]*h)/rays[:,2:]) * [1.,-1.] + [(w-1)*.5,(h-1)*.5]
        crop = target[y:y+s,x:x+r].astype("f")
        sample = cv.remap(crop,(uv-[x,y]).astype("f")[:,None,:],None,cv.INTER_LINEAR)
        votes += sample[:,0]
        views.append(eye/np.linalg.norm(eye))
    # Don't extrapolate a volume from a stationary view or pure optical zoom.
    if len(views)<4 or np.max(np.linalg.norm(np.array(views)-views[0],axis=1))<.015:
        return None
    return votes/len(views)


def _mesh(centres,rim,radii,half):
    rows,cols = radii.shape
    # Limit the radii rather than clipping Z, so the star sections cannot
    # fold over and their axis stays inside both end caps.
    cap = 1./np.maximum(.5,-rim[:,2])
    points = centres + rim*np.minimum(radii,cap)[:,:,None]
    vertices = np.vstack((points.reshape(-1,3),centres[[0,-1],0]))
    # Preserve the local contact plane, allowing no more than a mild shift.
    gap = vertices[:,2].min()+1.
    if gap>.25:
        return None
    vertices[:,2] -= gap
    vertices *= half
    ids = np.arange(cols)
    nxt = (ids+1)%cols
    base = (rows-1)*cols
    faces = np.vstack((_grid(rows,cols,True),
                       np.column_stack((np.full(cols,rows*cols),nxt,ids)),
                       np.column_stack((np.full(cols,rows*cols+1),base+ids,base+nxt))))
    # Keep compact patches while preserving precision for small props.
    digits = max(0,int(np.ceil(5-np.log10(half.min()))))
    vertices = vertices.round(digits)
    vertices[vertices[:,2]==vertices[:,2].min(),2] = -half[2]
    a,b,c = vertices.astype("f")[faces].transpose(1,0,2)
    if np.max(np.abs(vertices))>1.e6 or not np.any(np.cross(b-a,c-a),axis=1).all():
        return None
    return dict(shape="mesh",size=None,segments=None,bevel=None,
                vertices=vertices.tolist(),triangles=faces.tolist())


def proposals(shot,subject,frames,targets):
    """Return at most three local indexed-mesh edits. No pixels are copied."""
    objects = shot.document["objects"]
    spec = objects.get(subject) if isinstance(subject,str) else None
    if (not spec or spec.get("shape")!="box" or not 4<=len(frames)<=48
            or len(frames)!=len(targets)
            or any(type(t) is not int or not 1<=t<=shot.frames for t in frames)
            or len(set(frames))!=len(frames)):
        return []
    half = np.array(spec["size"],float)*.5
    centres,rim = _sections(int(np.argmax(half)))
    dr = .025
    radii = dr*np.arange(2,49)
    query = centres[:,:,None,:] + rim[:,None,:]*radii[:,None]
    votes = _support(shot,list(objects).index(subject),frames,targets,query.reshape(-1,3)*half)
    if votes is None:
        return []
    votes = votes.reshape(query.shape[:-1])
    if np.mean(votes[:,:,0]>.5)<.6:
        return []  # The prior centreline is mostly outside the evidence.
    results = []
    for label,threshold,bound in (("trim",.60,1.),("fit",.50,1.18),("tight",.78,1.10)):
        # Last supported extent fills small holes from reflections and partial
        # occlusion. Place the boundary halfway to the next radial sample.
        count = np.max(np.where(votes>=threshold,np.arange(1,len(radii)+1),0),axis=-1)
        size = np.minimum(bound,radii[0]+(count-.5)*dr)
        size = cv.GaussianBlur(np.pad(size,((0,0),(1,1)),mode="wrap"),(3,3),.65)[:,1:-1]
        edit = _mesh(centres,rim,size,half)
        if edit and all(p["objects"][subject]!=edit for _,p in results):
            results.append((f"visual hull {label}",{"objects":{subject:edit}}))
    return results
