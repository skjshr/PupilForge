"""Inspect bare geometry from the city shot through a diffuse clay pass."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np

from pupilforge import CITY_FRAMES
from pupilforge.gpu import Kernel
from pupilforge.metropolis import Motorway, ROOT

CLAY = b"""
extern "C" __global__ void clay(float *out,const float *nodes,const float *faces,
        const float *materials,const float *objects,const float *atlas,const float *lights,const float *cam){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    int w=cam[0],h=cam[1];
    if(x>=w||y>=h)return;
    int j=(int)cam[21];
    float u=rand2(x+933*j,y-j*471),v=rand2(x-j*803,y+4907*j);
    Stage stage{nodes,faces,materials,objects,atlas,lights,cam,0.f};
    V eye=load(cam+3);
    V ray=unit(load(cam+12)*cam[15]+load(cam+6)*(x+.5f+.5f*u-.5f*w)+load(cam+9)*(.5f*h-y-.5f-.5f*v));
    Hit hit=stage.intersect(eye,ray,270.f);
    float shade=.92f;
    if(hit.tri!=-1){
        V p=eye+ray*hit.t;
        V n={0,0,1};
        if(hit.tri>=0){
            const float *f=faces+24*hit.tri;
            const float *obj=objects+12*hit.inst;
            n=load(f+9)*(1-hit.u-hit.v)+load(f+12)*hit.u+load(f+15)*hit.v;
            n=unit(obj[11]==-2?turn(rollX(n,obj[6]),cosf(obj[8]),sinf(obj[8])):turn(obj[11]>=0?rollX(n,obj[8]):n,obj[6],obj[7]));
            if(dot(ray,n)>0)n=n*(-1);
        }
        V t=unit(cross3(n,fabsf(n.z)<.9f?V{0,0,1}:V{0,1,0}));
        float r=sqrtf(sat(.5f+.5f*u)),a=3.14159265f*v;
        V scatter=t*(r*cosf(a))+cross3(n,t)*(r*sinf(a))+n*sqrtf(sat(1-r*r));
        float dist=hit.t>25?9.f:hit.t>2?1.2f:.17f;
        Hit occ=stage.intersect(p+n*.0012f,scatter,dist);
        float ao=sat(occ.t/dist);
        V sun=unit(V{-.46f,-.67f,.86f}+scatter*.16f);
        bool lit=stage.intersect(p+n*.0012f,sun,45.f,true).tri==-1;
        float base=.32f+.16f*n.z+.12f*sat(-dot(n,ray));
        shade=(.29f+.71f*ao)*(base+(.16f+.29f*lit)*sat(dot(n,sun)));
        shade+= (.88f-shade)*(1-expf(-hit.t*.005f));
    }
    float *pix=out+4*(y*w+x);
    if(!j){pix[0]=shade*.91f;pix[1]=shade*.964f;pix[2]=shade;pix[3]=hit.t;}
    else{pix[0]+=shade*.91f;pix[1]+=shade*.964f;pix[2]+=shade;pix[3]+=hit.t;}
}
"""


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--frame",type=int,choices=range(1,CITY_FRAMES+1),default=51)
    p.add_argument("--lens",type=float,default=1.,help="Focal length multiplier (0.92 to 1.23)")
    p.add_argument("--out",type=Path,default=Path("clay.png"))
    args=p.parse_args()
    if not .92<=args.lens<=1.23:
        p.error("--lens must be between 0.92 and 1.23")
    renderer=Motorway()
    renderer.kernel.close()
    renderer.wet=False
    renderer.kernel=Kernel((ROOT/"camera.hip").read_bytes()+b"\n"+
                           (ROOT/"metropolis.hip").read_bytes()+CLAY,b"clay")
    rgb,_,_=renderer.render(args.frame,1920,spp=32,lens=args.lens)
    renderer.kernel.close()
    from pupilforge.sensor import maps
    coords,_=maps(1920)
    clay=cv.remap(rgb,*coords[1],cv.INTER_LINEAR)
    ok,image=cv.imencode(".png",np.clip(clay[:,:,::-1]*255,0,255).astype("uint8"))
    if not ok:
        raise RuntimeError("PNG encoding failed")
    with args.out.open("xb") as f:
        f.write(image)


if __name__=="__main__":
    main()
