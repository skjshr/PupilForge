// Per-model BLAS, 24 float triangle records. The same forest is used for
// camera, secondary, shadow and ambient rays. Coordinates in metres.
D V cross3(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
D V splat(float x){return {x,x,x};}
D V blend(V a,V b,float k){return a+(b-a)*k;}
D V invvec(V a){return {1/(a.x+1e-12f),1/(a.y+1e-12f),1/(a.z+1e-12f)};}
D V refl(V v,V n){return v-n*(2*dot(n,v));}
D float fifth(float a){return sq(sq(a))*a;}
D float fract2(float a,float b){return .5f+.5f*rand2((int)a,(int)b);}
D V turn(V a,float c,float s){return {c*a.x-s*a.y,s*a.x+c*a.y,a.z};}
D V incline(V v,float a){
    return {v.x*cosf(a)-v.z*sinf(a),v.y,v.x*sinf(a)+v.z*cosf(a)};
}
D V rollX(V a,float angle){
    float c=cosf(angle),s=sinf(angle);
    return {a.x,c*a.y-s*a.z,s*a.y+c*a.z};
}
// Steering wheel, fingers and cuff share a tilted axis. Positive turns
// bring the top of the rim to the driver's right. Keep the parameter t
// of every ray invariant, including reflected rays on the gauge cover.
D V steer(V v,float angle){
    V axis=unit(V{0,.954f,-.30f});
    float c=cosf(angle),s=sinf(angle);
    return v*c+cross3(axis,v)*s+axis*((1.f-c)*dot(axis,v));
}
D V bladeAxes(V p,float angle,bool world){
    const V a={-1,0,0},b={0,-.531f,.847f},n={0,.847f,.531f};
    V x=a*cosf(angle)+b*sinf(angle),y=b*cosf(angle)-a*sinf(angle);
    return world?x*p.x+y*p.y+n*p.z:V{dot(p,x),dot(p,y),dot(p,n)};
}
#if defined(__HIP_DEVICE_COMPILE__)
D float nearBox(const float *p,V origin,V rev,float far){
    V a=(load(p)-origin)*rev,b=(load(p+3)-origin)*rev;
    float lo=fmaxf(fmaxf(fminf(a.x,b.x),fminf(a.y,b.y)),fminf(a.z,b.z));
    float hi=fminf(fminf(fmaxf(a.x,b.x),fmaxf(a.y,b.y)),fmaxf(a.z,b.z));
    return hi>=fmaxf(.00028f,lo)&&lo<far ? lo : 1.e8f;
}
#else
D float lowSlab(float a,float b){return a<b?a:b;}
D float highSlab(float a,float b){return a>b?a:b;}
D float nearBox(const float *p,V origin,V rev,float far){
    V a=(load(p)-origin)*rev,b=(load(p+3)-origin)*rev;
    // A direction cancelling the inverse bias can produce 0 * infinity.
    // Preserve fminf/fmaxf's single-NaN behavior on those parallel slabs.
    if(!(fabsf((a.x+b.x)+(a.y+b.y)+(a.z+b.z))<3.4e38f)){
        float lo=fmaxf(fmaxf(fminf(a.x,b.x),fminf(a.y,b.y)),fminf(a.z,b.z));
        float hi=fminf(fminf(fmaxf(a.x,b.x),fmaxf(a.y,b.y)),fmaxf(a.z,b.z));
        return hi>=fmaxf(.00028f,lo)&&lo<far ? lo : 1.e8f;
    }
    float lo=highSlab(highSlab(lowSlab(a.x,b.x),lowSlab(a.y,b.y)),lowSlab(a.z,b.z));
    float hi=lowSlab(lowSlab(highSlab(a.x,b.x),highSlab(a.y,b.y)),highSlab(a.z,b.z));
    return hi>=highSlab(.00028f,lo)&&lo<far ? lo : 1.e8f;
}
#endif
struct Hit {float t,u,v; int tri,inst;};
struct Surface {V c,e,n;float rough,metal;int k;};
struct Stage {
    const float *nodes,*faces,*materials,*objects,*atlas,*lights,*cam;
    float time;
    D V origin(const float *obj)const{
        return load(obj+3)+V{obj[10]*time,obj[9]*time,0};
    }
    D float lateral(V p)const{
        // Signed distance to a circular road, stable near the centre line.
        float R=cam[25];
        if(R<0){
            p=turn(p,cam[68],-cam[69]);
            p.x+=cam[67];
        }
        return (p.x*(2*R-p.x)-p.y*p.y)/(R+copysignf(sqrtf(sq(R-p.x)+sq(p.y)),R));
    }
    D float azimuth(V p)const{
        if(cam[25]>=0)return atan2f(p.y,cam[25]-p.x);
        p=turn(p,cam[68],-cam[69]);
        return atan2f(-p.y,p.x+cam[67]-cam[25]);
    }
    D Hit intersect(V org,V dir,float far,bool any=false,bool interior=false)const{
        Hit h={far,0,0,-1,-1};
        if(dir.z<-.00001f && org.z>0){
            float d=-org.z/dir.z;
            if(d<h.t && fabsf(lateral(org+dir*d))<5.72f){
                h.t=d;h.tri=-2;
            }
        }
        // The two fixed cabin instances come first. The boulevard wheel is
        // immediately before the final city instance, after all traffic.
        int count=(int)cam[18];
        for(int slot=0;slot<(interior?(cam[25]<0?3:2):count);++slot){
            int j=interior&&slot==2?count-2:slot;
            const float *obj=objects+12*j;
            V o=org-origin(obj),r=dir;
            if(obj[11]==-5){
                // The complete column, wheel and sleeve fit in 65 cm
                // about the hub. Most secondary rays point away from it.
                float dt=dot(o,dir);
                if(dt>.65f||-dt>h.t+.65f||dot(o,o)-dt*dt>.4225f)continue;
                float angle=-(obj[6]+obj[7]*time);
                o=steer(o,angle); r=steer(r,angle);
            }else if(obj[11]==-3){
                float angle=obj[6]+obj[7]*time;
                o=bladeAxes(o,angle,false); r=bladeAxes(r,angle,false);
            }else if(obj[11]==-2){
                if(fabsf(o.z)>1&&fabsf(dir.z)<.0001f)continue;
                float dt=dot(o,dir);
                if(dt>1.25f||-dt>h.t+1.25f||dot(o,o)-dt*dt>1.6f)continue;
                float angle=-obj[6]-obj[7]*time;
                o=rollX(turn(o,cosf(obj[8]),-sinf(obj[8])),angle);
                r=rollX(turn(r,cosf(obj[8]),-sinf(obj[8])),angle);
            }else{
                o=turn(o,obj[6],-obj[7]); r=turn(r,obj[6],-obj[7]);
                if(obj[11]==-4){
                    o=incline(o,-obj[8]);
                    r=incline(r,-obj[8]);
                }else if(obj[11]>=0){
                    // Every vehicle is followed by two axles. Discard the whole
                    // group if the line misses its conservative bounding sphere.
                    V v=o-V{0,3.f,1.42f};
                    float d=dot(v,r);
                    if(d>4.4f||d<-h.t-4.4f||dot(v,v)-d*d>19.36f){slot+=2;continue;}
                    o=rollX(o,-obj[8]);r=rollX(r,-obj[8]);
                }
            }
            V rev=invvec(r);
            const float *tree=nodes+8*(int)obj[0];
            if(nearBox(tree+8,o,rev,h.t)>=h.t)continue;
            const int firstLeaf=(int)tree[0];
            const float entryFar=h.t;
            int idx=1;
#if defined(__HIP_DEVICE_COMPILE__)
            // A heap node's binary digits already encode its path. Keep a bit
            // per level for unvisited siblings, avoiding a private stack array.
            unsigned pending=0;
#else
            int stack[30],sp=0;
#endif
            while(true){
                if(idx>=firstLeaf){
                    const float *p=tree+8*idx;
                    int end=(int)obj[1]+(int)p[6]+(int)p[7];
                    for(int k=end-(int)p[7];k<end;k++){
                        const float *f=faces+k*24;
                        V e1=load(f+3),e2=load(f+6),q=cross3(r,e2);
                        float det=dot(e1,q);
                        if(fabsf(det)<1.e-13f)continue;
                        V t=o-load(f);
                        float scale=1/det;
                        float u=dot(t,q)*scale;
                        if(u<0 || u>1)continue;
                        V w=cross3(t,e1);
                        float v=dot(r,w)*scale;
                        if(v<0||u+v>1)continue;
                        float d=dot(e2,w)*scale;
                        if(d>.00028f&&d<h.t){
                            h={d,u,v,k,j};
                            if(any)return h;
                        }
                    }
                }else{
                    int a=idx*2;
                    float l=nearBox(tree+8*a,o,rev,h.t),b=nearBox(tree+8*(a+1),o,rev,h.t);
                    if(l<h.t || b<h.t){
                        idx=a+(l>b);
#if defined(__HIP_DEVICE_COMPILE__)
                        pending=(pending<<1)|unsigned(l<h.t && b<h.t);
#else
                        if(l<h.t && b<h.t)stack[sp++]=a+(l<=b);
#endif
                        continue;
                    }
                }
                do{
#if defined(__HIP_DEVICE_COMPILE__)
                    if(!pending)break;
                    int up=__builtin_ctz(pending);
                    idx=(idx>>up)^1;
                    pending=(pending>>up)&~1u;
#else
                    if(!sp)break;
                    idx=stack[--sp];
#endif
                    if(h.t==entryFar || nearBox(tree+8*idx,o,rev,h.t)<h.t)goto visit;
                }while(true);
                break;
                visit:;
            }
        }
        return h;
    }
    D V sky(V dir)const{
        float band=expf(-fabsf(dir.z)*3.5f);
        float u=dir.x+cam[20]/cam[25],v=dir.z;
        float bank=noise(u*3,v*4)+.48f*noise(u*7,v*10)+.21f*noise(u*19,v*23);
        float lamp=expf(-sq((u+.06f)*2.46f)-sq((v-.27f)*4.6f));
        if(cam[25]<0){
            // Anchor the low cloud ceiling in world space on the bend.
            // Each layer receives a different mix of sodium and LED spill.
            float angle=cam[20]/cam[25];
            V world=turn(dir,cosf(angle),-sinf(angle));
            float depth=1.f/fmaxf(.095f,.14f+.85f*v);
            float a=(world.x+.009f*cam[2])*depth,b=world.y*depth;
            float low=noise(a*1.41f,b*1.76f)+.48f*noise(a*3.44f,b*4.6f)+.24f*noise(a*8,b*9);
            float high=noise(a*.74f-3.f,b*.62f+4.f);
            float scatter=sat(.47f+.34f*low+.24f*high);
            V ceiling=blend(V{.024f,.025f,.023f},V{.087f,.082f,.070f},scatter);
            return ceiling+V{.088f,.077f,.065f}*(band+.58f*lamp)*
                   fmaxf(.18f,.59f+.48f*bank+.71f*scatter+.37f*low);
        }
        return V{.022f,.027f,.036f}+V{.079f,.059f,.039f}*(band+.49f*lamp)*(.96f+.49f*bank);
    }
    D V normal(const Hit &hit,V r)const{
        const float *f=faces+24*hit.tri,*obj=objects+12*hit.inst;
        V n=load(f+9)*(1-hit.u-hit.v)+load(f+12)*hit.u+load(f+15)*hit.v;
        if(dot(n,n)<1.e-6f)n=cross3(load(f+3),load(f+6));
        if(obj[11]==-4)n=incline(n,obj[8]);
        if(obj[11]==-5)n=steer(n,obj[6]+obj[7]*time);
        else if(obj[11]==-3)n=bladeAxes(n,obj[6]+obj[7]*time,true);
        else if(obj[11]==-2)n=turn(rollX(n,obj[6]+obj[7]*time),cosf(obj[8]),sinf(obj[8]));
        else n=turn(obj[11]>=0?rollX(n,obj[8]):n,obj[6],obj[7]);
        n=unit(n);
        if(dot(n,r)>0)n=n*(-1);
        return n;
    }
    // Shared by primary, specular, transmission and bounce rays. Keeping a
    // single device copy reduces cold HIPRTC compile time and code size.
#if defined(__HIP_DEVICE_COMPILE__)
    __device__ __attribute__((noinline))
#else
    D
#endif
    Surface surface(const Hit &hit,V p,V r)const{
        const float *f=faces+24*hit.tri,*obj=objects+12*hit.inst;
        const float *m=materials+9*((int)obj[2]+(int)f[18]);
        V n=normal(hit,r);
        V c=load(m),e=load(m+4);
        float rough=m[3],metal=m[7];
        int k=m[8];
        if(k==3&&obj[11]>0){
            if((int)obj[11]==1)c=V{.53f,.52f,.45f};
            if((int)obj[11]==2)c=V{.033f,.039f,.042f};
        }
        if(k==4&&obj[11]>=0){
            V local=rollX(turn(p-origin(obj),obj[6],-obj[7]),-obj[8]);
            // Automotive glazing has a shallow compound curvature.
            n=unit(n+V{local.x*.13f,0,.095f*local.x*local.x});
        }
        if(k==3){
            V local=turn(p-origin(obj),obj[6],-obj[7]);
            if(obj[11]>=0)local=rollX(local,-obj[8]);
            float grain=noise(local.x*266,local.y*63+local.z*209);
            float height=local.z;
            float dirt=expf(-height*3.9f)*sat(.62f+.26f*noise(local.x*16,local.z*4)+grain*.22f);
            float wash=noise(local.x*94,local.z*7)+.53f*noise(local.x*53,local.z*6);
            c=blend(c,V{.093f,.081f,.067f},sat(dirt*(.71f+.31f*wash)));
            float droplets=noise(local.x*179+local.y*81,local.z*455-local.y*124);
            float runoff=sat((noise(local.x*272,local.z*1.8f)+.21f*grain-.41f)*3.1f);
            float film=.08f*runoff+.09f*sat((droplets-.51f)*2.8f);
            float coat=sat(.33f+.25f*height-.53f*dirt+film);
            c=c*(.45f+.31f*dirt-.117f*runoff);
            rough=.157f+.22f*dirt+.019f*grain-.093f*coat;
            // Broad pressed quarter panels, with a second high-frequency coat normal.
            float edge=expf(-sq((height-.582f)*13));
            float bend=.103f*local.x*sat(1.7f-local.y);
            float press=.028f*sin(10*local.x)*expf(-sq((height-.75f)*5));
            n=n+V{press+film*grain*.09f,.011f*grain*coat,.014f*wash+.012f*runoff};
            n=unit(n+V{bend+grain*.003f,.002f*wash,grain*.004f+edge*.044f});
            if(cam[25]<0&&obj[11]>=0){
                // The finish picks up road salt behind the wheel arches
                // and a fine, irregular peel in the top coat. Keep this
                // field attached to the body even when the driver turns.
                float u=local.x+.59f*local.y;
                float v=local.z-.47f*local.y;
                float washout=noise(u*29.f,v*2.f);
                float spray=sat(1.17f-height*1.92f+.085f*washout);
                float pepper=noise(u*714.f,v*651.f);
                float grime=spray*sat(.45f+grain*.38f+washout*.17f+.24f*pepper);
                c=blend(c,V{.041f,.034f,.027f},grime);
                // Orange peel is subdued on a water-covered top coat.
                float peel=.0028f+.0034f*spray;
                n=unit(n+turn(V{noise(u*243.f,88.f*v),pepper,
                    noise(114.f*u,136.f*v)}*peel,obj[6],obj[7]));
                rough+=.13f*grime;
                // Rolled sill, scallop above the pressed crease and a small
                // depression around each handle distort reflected buildings.
                float side=sat(3.6f*(fabsf(n.x)-.57f));
                float pull=expf(-sq((height-.849f)*23.f)-
                                sq(fminf(fabsf(local.y-1.384f),fabsf(local.y-2.246f))*7.4f));
                float belt=.155f*expf(-sq((height-.826f)*14.f))
                         -.097f*expf(-sq((height-.684f)*22.f))
                         -.172f*expf(-sq((height-.332f)*19.f));
                // Each stamped door turns back towards its seam. A shallow
                // crown changes the reflected strip from one panel to the
                // next. Use the local longitudinal axis for water flow here.
                float along=local.y;
                // Match the sliding door on the taxi and the sloped shut
                // line of the merging sedan. The other bodies lack this lip.
                float joint=along-(hit.inst==6?2.244f:2.10f-.221f*sat((height-.238f)/.744f));
                float returnLip=(hit.inst==6||hit.inst==3)?joint*expf(-sq(joint*17.f)):0.f;
                float crown=.024f*sinf(4.1f*along+height*1.3f)+1.92f*returnLip;
                float barrel=(height-.59f)*(.16f+.137f*cosf(4.6f*along));
                float flow=noise(along*21.f+height*7.f,height*3.7f);
                float run=sat((.53f*washout+.77f*flow+.2f*grain-.13f)*1.65f);
                V delta=V{0,crown+.012f*flow+.008f*grain,
                          belt-.22f*pull+barrel+.017f*flow-.027f*run};
                rough+=side*(.011f+.069f*run+.046f*spray);
                n=unit(n+turn(delta,obj[6],obj[7])*side);
                // The return into the licence recess and the two quarter
                // panels have different curvature. Let the reflected lamps
                // bend into the crease, staying fixed in car coordinates.
                float aft=sat(1.f-2.1f*local.y)*sat(-n.y*1.7f);
                float shoulder=expf(-sq((height-.505f)*15.f));
                float valley=expf(-sq((height-.634f)*10.f));
                float arch=expf(-sq((fabsf(local.x)-.31f)*6.3f));
                V roll={.155f*arch*local.x*valley,0,.092f*shoulder-.067f*valley};
                n=unit(n+turn(roll,obj[6],obj[7])*aft);
                float splash=sat((.57f-height)*3.7f+.13f*washout);
                float swirl=noise(61.f*u+17.f*v,437.f*v+26.f*washout);
                float etch=splash*sat((swirl+.32f*pepper-.44f)*2.44f);
                c=c*(1-.39f*side-.29f*aft)+V{.012f,.010f,.008f}*etch;
                // Dark basecoat under the transparent film. The convex
                // shoulder and rolled upper edge remain bright in reflection.
                if(hit.inst==3){
                    float crown=sat((height-.744f)*8.f);
                    float rim=sat((fabsf(local.x)-.62f)*4.4f);
                    float centre=sat((.70f-local.y)*2.f)*(1.f-.72f*rim);
                    float rear=sat((height-.22f)*4.f)*centre;
                    c=c*V{.63f,.70f,.77f}*(.74f-.29f*rear+.14f*crown);
                    float fillet=expf(-sq((height-.904f)*34.f));
                    float crease=expf(-sq((height-.432f)*21.f));
                    V bend={.028f*local.x*rear,0,centre*(.054f*fillet-.072f*crease)};
                    n=unit(n+turn(rollX(bend,obj[8]),obj[6],obj[7]));
                }
                rough=fmaxf(.068f,rough-.027f+.061f*etch);
            }
        }
        if(k==3&&hit.inst==0&&obj[11]<0.f&&cam[25]<0&&p.z>.43f){
            // The windshield wiper does not sweep the painted bonnet.
            // Sample spherical cap slopes in metres on the moving panel.
            // Pinned drops elongate along the direction of travel.
            V q=p-origin(obj);
            float across=(q.x+.021f*q.y)*94.f;
            float along=q.y*76.f;
            float cellX=floorf(across),cellY=floorf(along);
            float size=fract2(cellX+223.f,cellY-61.f);
            float x=wrap(across)-.22f-.56f*fract2(cellX,cellY+3.f);
            float y=wrap(along)-.24f-.47f*fract2(cellX+88.f,cellY);
            float w=.066f+.132f*size;
            float dx=x/w,dy=y/(w*(.91f+.33f*size));
            float radial=dx*dx+dy*dy;
            float cap=sat((1.f-radial)*6.1f)*sat(6.3f*(size-.24f));
            float ripple=noise(q.x*73.f,q.y*13.f);
            V slope={dx*.63f,dy*.67f-.059f,0};
            n=unit(n+slope*cap+V{.005f*ripple,.009f*ripple,0});
            rough=fmaxf(.043f,rough*(1.f-.43f*cap));
            c=c*(1.f-.29f*cap);
        }
        if((k==3||k==4)&&obj[11]>=0&&hit.t<17.f){
            // Body-locked runoff and isolated beads. Use a gentler slope on
            // paint so a single disturbed highlight never blankets a panel.
            V local=rollX(turn(p-origin(obj),obj[6],-obj[7]),-obj[8]);
            float u=local.x+.41f*local.y,v=local.z+.33f*local.y;
            float trail=noise(134.f*u+.27f*noise(57*u,4*v),5.8f*v);
            float drip=sat((trail-.39f)*3.45f);
            float x=87*u+.31f*noise(32*u,61*v),y=86*v;
            float seed=fract2(floorf(x),floorf(y));
            float dx=wrap(x)-.26f-.46f*seed,dy=wrap(y)-.5f;
            float cap=sat(1.f-29.f*(sq(dx)+sq(dy)*.67f))*sat((seed-.52f)*7.f);
            float scale=(k==3?.64f:1.f)*sat((17.f-hit.t)*.115f);
            V slope=V{.047f*trail*drip+dx*cap*3.6f,0,dy*cap*3.4f-.009f*drip};
            n=unit(n+turn(rollX(slope,obj[8]),obj[6],obj[7])*scale);
            c=c*(1.f-scale*(.17f*drip+.29f*cap));
            rough*=1.f-.33f*scale*drip;
            if(cam[25]<0){
                // Beads are dense under the lip, sparse in the slipstream.
                // Use the projected drop diameter for subpixel attenuation.
                float X=local.x*226.f+.52f*trail+local.y*94.f;
                float Y=local.z*192.f+local.y*53.f;
                float a=fract2(floorf(X)+61,floorf(Y)+22);
                float b=fract2(floorf(X),floorf(Y)-8);
                float du=wrap(X)-.27f-.46f*a,dv=wrap(Y)-.3f-.4f*b;
                float radius=.092f+.21f*a;
                float bead=sat((1-(du*du+.65f*dv*dv)/sq(radius))*2.3f);
                float coverage=bead*sat((b-.46f)*4)*sat(.008f*cam[15]/hit.t);
                V tilt=turn(rollX(V{du,0,dv},obj[8]),obj[6],obj[7]);
                n=unit(n+tilt*(1.21f*coverage));
                rough*=1-.31f*coverage;
                c=c*(1-.33f*coverage);
            }
        }
        if((k==15||k==16)&&fabsf(n.z)<.8f){
            // Unbend the deck before laying out tile courses and rainscreen panels.
            bool tile=k==15;
            float theta=azimuth(p);
            bool side=fabsf(n.x*cosf(theta)-n.y*sinf(theta))>.7071f;
            float u=side?cam[20]+cam[25]*theta:lateral(p);
            float span=tile?.240f:1.55f,pitch=tile?.075f:.825f;
            float x=u/span,y=(p.z+.005f)/pitch;
            float fx=wrap(x)-.5f,fy=wrap(y)-.5f;
            float dx=(.5f-fabsf(fx))*span,dy=(.5f-fabsf(fy))*pitch;
            float width=tile?.006f:.016f;
            float foot=fmaxf(.001f,hit.t/cam[15]);
            float joint=sat(.5f+(.5f*width-fminf(dx,dy))/foot)*fminf(1.f,width/foot);
            float resolve=sat(1.2f-foot/pitch);
            float batch=fract2(floorf(x),floorf(y)+42.f)-.5f;
            float film=noise(u*4.6f,p.z*1.19f);
            float drip=sat((noise(u*23,p.z*.73f)+film*.64f-.21f)*1.25f);
            float rainline=drip*(.25f+.75f*expf(-dy*12));
            c=c*(1+batch*(tile?.39f:.21f)*resolve-.73f*joint-.31f*rainline+.08f*film);
            float slope=(tile?.095f:.037f)*joint;
            V horizontal=unit(cross3(V{0,0,1},n));
            n=unit(n+horizontal*(slope*fx+.009f*film+.013f*batch*resolve)
                    +V{0,0,1}*(slope*fy+.011f*resolve*batch));
            rough=fmaxf(.16f,rough-.125f*rainline+.19f*joint+.082f*batch*resolve);
        }
        if(k==14){
            // Road grime accumulates near the hinges and the bottom of the
            // alloy doors. The brush marks follow each rolled sheet.
            V local=rollX(turn(p-origin(obj),obj[6],-obj[7]),-obj[8]);
            float x=local.x+local.y,z=local.z;
            float streak=noise(x*51,z*1.37f)+.52f*noise(x*177,z*4.8f);
            float dust=noise(x*223,z*326);
            float brushed=noise(x*5.9f,z*612);
            float runoff=sat(.42f+.44f*streak+.18f*dust);
            float grime=sat((1.91f-z)*.79f+streak*.49f+.32f*dust);
            float rub=.5f*sat(1-sq((z-1.14f)*13.f));
            c=blend(c,V{.115f,.093f,.063f},sat(.07f+runoff*.16f+grime*.63f+rub));
            c=c*(.94f+.075f*brushed+.072f*dust);
            rough=.236f+.12f*grime+.04f*runoff+.026f*brushed;
            n=unit(n+V{.013f*streak,.026f*noise(x*1.8f,z*2),.018f*brushed+.012f*dust});
        }
        if(k==41){
            // Galvanized W beam. Work in metres along the curved run so
            // that the same streaks appear in the mirror and in the paint.
            float y=cam[20]+cam[25]*azimuth(p),z=p.z;
            float bay=(y+63.f)/2.8f;
            float post=2.8f*wrap(bay+.5f-.318f/2.8f)-1.4f;
            float salt=noise(1.12f*y,6.2f*z);
            float flow=noise(19.f*y+salt,3.3f*z);
            float dust=noise(81.f*y,28.f*z);
            // Water collects on the upturned lips and runs from fixings
            // on the seam. The sheltered strip underneath stays dull.
            float lip=sat(.18f+1.14f*n.z+.35f*salt+.24f*flow);
            float apron=sat((.796f-z)*8.f)*sat((z-.592f)*9.f);
            float run=sat(1.3f-16.f*fabsf(post+.021f*flow))*apron;
            float oxide=sat(.21f+.52f*salt+.41f*flow+.16f*dust+.47f*run-.4f*lip);
            float splash=sat(1.2f-1.45f*z+.24f*salt+.17f*dust);
            c=blend(c,V{.112f,.106f,.091f},.47f*oxide+.33f*splash);
            c=c*(.95f+.18f*salt+.11f*dust-.38f*run-.21f*lip);
            rough=fmaxf(.094f,rough+.13f*oxide+.054f*splash-.158f*lip+.025f*dust);
            metal*=1.f-.51f*oxide-.28f*splash;
            // Broad waves between the posts bend reflected stripes more
            // strongly than fine crystalline bloom under the water film.
            float slant=noise(y*1.9f,z*12.f);
            float slope=.028f*slant+.012f*flow+.011f*dust;
            V tangent={sinf(azimuth(p)),cosf(azimuth(p)),0};
            n=unit(n+tangent*slope+V{0,0,.051f*salt+.038f*slant+.023f*dust});
            k=0; // Shade the finished steel with ordinary metallic reflection.
        }
        if(k==40){
            // Skin, nail and knuckle colour follow the moving hand. Limit
            // pore relief to the narrow surface lobe on the back of the hand.
            float angle=obj[6]+obj[7]*time;
            V q=steer(p-origin(obj),-angle);
            float u=q.x-.32f*q.z, v=q.y+.51f*q.z;
            float freckle=noise(u*186.f,v*156.f);
            float flush=noise(47.f*u,55.f*v);
            float vein=expf(-sq(14.f*(noise(53.f*u,22.f*v)+.17f*freckle)));
            c=c*V{.95f+.098f*flush-.093f*vein,.95f+.055f*flush,.93f-.01f*flush};
            // A nail reflects the cool spill of the dials across a smooth
            // plate. The softer surrounding skin absorbs it unevenly.
            float plate=sat((.55f-rough)*10.f);
            float patch=noise(u*69.f+.31f*flush,v*112.f-.11f*freckle);
            c=c*(.86f+.16f*freckle+.070f*noise(791.f*u,748.f*v)+.089f*patch);
            c=c*blend(V{1.02f,.96f,.943f},V{1.06f,1.09f,1.04f},plate);
            rough=fmaxf(.25f,rough-.117f+.076f*freckle);
            V grain=steer(V{noise(360*u,434*v),freckle,noise(540*u,419*v)},angle);
            n=unit(n+grain*(.061f-.054f*plate));
        }
        if(k==9){
            // Stamped white reflective sheeting, partly shadowed by the plate recess.
            V local=turn(p-origin(obj),obj[6],-obj[7]);
            float lamp=expf(-sq((fabsf(local.x)-.117f)*16.f))*sat(1-(.71f-local.z)*6);
            e=e+V{.16f,.165f,.149f}*lamp;
            c=c*(.73f+.08f*noise(local.x*537,local.z*329));
        }
        if(k==19)e=e*cam[29];
        if(k==7 || k==8){
            float brake=2.f*(obj[11]-(int)obj[11]);
            e=e*(k==7?(.78f+2.64f*brake):(.001f+brake));
            if(cam[25]<0&&obj[11]>=0){
                float hot=sat(.6f*e.x);
                // The high stop strip and the LED cores outshine the
                // light guides. Retain separate diodes in oblique views.
                float direct=sat(-dot(n,r));
                float gain=hit.inst==3?.54f:1.36f;
                e=e*(1.f+gain*hot*brake*direct);
                if(hit.inst==3){
                    // The housing turns around the outer quarter. Each
                    // reflector sends its peak close to the road axis.
                    V q=rollX(turn(p-origin(obj),obj[6],-obj[7]),-obj[8]);
                    V look=rollX(turn(r,obj[6],-obj[7]),-obj[8]);
                    float wing=sat((fabsf(q.x)-.62f)*3.7f);
                    float toe=copysignf(.043f+.22f*wing,q.x);
                    float lift=sq((look.z+.036f)*4.4f);
                    float aligned=1.f/(1.f+sq((look.x+toe)*2.76f)+lift);
                    // Moulded ribs are fixed to the reflector. Tiny cells
                    // merge beyond the footprint of the ray.
                    float rib=sat(.48f+.54f*cosf((fabsf(q.x)+.19f*q.z)*788.f));
                    float close=sat((11.f-hit.t)*.14f);
                    float optic=1.f-close*(1.f-rib)*.57f;
                    float beam=.36f+.87f*aligned;
                    float die=sat((m[4]-7.f)*.07f);
                    float level=(.34f+.26f*direct)*(.48f+.65f*die)*beam;
                    e=e*V{1.f,1.61f,.71f}*(optic*level);
                }
            }
        }
        if(k==2&&cam[25]<0){
            // Runoff from the welded stiffeners collects in the lower flange.
            // Match the cross slope and stiffener pitch in arc_deck._overpass.
            float x=lateral(p);
            float level=p.z-.011f*x;
            float runoff=noise(x*12.7f,level*.77f)+.43f*noise(x*34.f,level*1.7f);
            float foot=sat((6.51f-level)*3.8f);
            float seam=fabsf(wrap(x/2.7f+.5f)-.5f);
            float scale=sat(1.35f-16.f*seam+.37f*runoff);
            float chip=noise(x*52.f,level*49.f);
            float rust=sat((scale+.52f*foot+.34f*runoff+.22f*chip-1.11f)*4.55f);
            c=blend(c,V{.106f,.049f,.022f},rust);
            c=c*(.91f+.19f*runoff+.076f*chip-.38f*scale-.21f*foot);
            rough+=.21f*rust-.13f*sat(runoff);
        }
        if(k==5||k==6){
            V local=obj[11]==-5?steer(p-origin(obj),-obj[6]-obj[7]*time):
                                turn(p-origin(obj),obj[6],-obj[7]);
            float u=local.x+local.y*.74f,v=local.z+local.y*.29f;
            if(k==5){
                // The door card and instrument hood both have a shallow,
                // moulded grain. Project the latter in the horizontal plane
                // to keep the stitching and stipple from stretching.
                if(cam[25]<0&&n.z>.54f){
                    u=local.x+.11f*local.y;
                    v=local.y+.13f*local.z;
                }
                float s=noise(u*750,v*750);
                if(cam[25]<0){
                    float leather=noise(u*326.f+1.63f*s,v*262.f+s);
                    float crease=noise(u*37.f,v*47.f);
                    c=c*(1.1f+.21f*leather+.089f*crease);
                    rough=fmaxf(.421f,rough+.11f*leather-.063f*sat(n.z));
                }
                c=c*(.94f+.24f*s);
                n=unit(n+V{s,noise(u*550+21,v*500),0}*.047f);
            }else{
                float roadY=cam[20]+cam[25]*azimuth(p);
                // For the crossing ramp the joint direction runs across the road.
                if(cam[25]<0&&p.z>5.75f)roadY=lateral(p);
                float drip=noise(roadY*22,p.z*1.8f),aggregate=noise(roadY*260,p.z*180);
                float streak=sat(noise(roadY*7,p.z)*.95f+.55f*drip-.28f);
                float mould=wrap(roadY/2.8f)-.5f;
                float gap=sat(1.f-fabsf(mould)*204.f);
                float stain=sat((.39f-p.z+.11f*drip)*3.3f);
                c=c*(1-.57f*gap-.32f*streak-.47f*stain);
                rough=fmaxf(.24f,rough-.19f*streak-.06f*stain);
                float patch=noise(roadY*1.4f,p.z*.92f);
                c=c*(.87f+.24f*patch+.14f*aggregate+.12f*drip)*(.51f+.49f*sat(p.z*3));
                if(cam[25]<0&&p.z>5.75f){
                    float dripLine=wrap(roadY/2.7f+.5f)-.5f;
                    float f=sat(1.3f-18.f*fabsf(dripLine)+.44f*drip);
                    float seep=sat(1.05f-(p.z-.011f*roadY-7.18f)*3.6f);
                    c=c*(.9f-.49f*f-.24f*seep+.16f*noise(roadY*1.7f,p.z*.75f));
                }
                if(cam[25]<0&&p.z<1.28f){
                    // Runoff from seams, exposed aggregate and a band of
                    // darkened cement behind the foot of the guard rail.
                    float pour=noise(roadY*.51f,p.z*7);
                    float edge=sat(1.6f-6.4f*p.z+.22f*pour);
                    float streaks=noise(roadY*49.f+drip*.3f,p.z*.37f);
                    // Deposits under the coping, with a different run length
                    // on either side of the shuttering seam.
                    float runoff=noise(roadY*2.7f,p.z*1.9f);
                    float band=sat((p.z-.79f+.108f*runoff)*8.f);
                    // On the open parapet the cement high on the casting dries
                    // between showers. Keep the soaked toe and cap darker.
                    float inner=sat(-lateral(p)-4.3f);
                    float dry=sat(.28f+1.2f*p.z-.38f*band-.18f*runoff);
                    float value=.61f+.187f*pour-.31f*edge-.12f*streaks-.19f*band+.10f*runoff;
                    c=c*(fmaxf(.071f,value)+inner*dry*(.327f+.114f*pour));
                    rough=fmaxf(.19f,rough-.17f*edge-.112f*sat(streaks));
                }
                n=unit(n+V{0,aggregate,drip}*.044f);
            }
        }
        if(f[19]){
            float u=f[19]==1?hit.u+hit.v:hit.u;
            float v=f[19]==1?hit.v:hit.u+hit.v;
            if(k==18){
                // Slight outward bow of a sealed insulating glass module.
                float a=2*u-1,b=2*v-1;
                V side=unit(cross3(V{0,0,1},n));
                float bow=.008f+.022f*fract2(f[22],58);
                if(cam[25]<0){
                    float sheet=f[22];
                    float course=floorf(sat(u)*fmaxf(1.f,roundf(f[20]/1.55f)));
                    // A curtain wall is assembled from individually shimmed
                    // units. Break the opposite skyline up at the joints.
                    float tilt=(fract2(sheet,course)-.5f)*.048f;
                    float plumb=(fract2(course,sheet+5)-.5f)*.023f;
                    n=unit(n+side*tilt+V{0,0,plumb});
                    bow*=1.28f;
                    if(f[20]>.77f&&f[20]<1.04f&&f[21]>2.9f){
                        // Slender panes are stiff along the tall edge.
                        // Flex across their width. The packing blocks give
                        // each sheet a small independent lean at the sill.
                        float shim=fract2(31,sheet)-.5f;
                        float bend=(.021f+.039f*fract2(4,sheet))*a*(1-b*b);
                        float temper=.0028f*sinf(39.f*v+11.f*shim);
                        n=unit(n+side*(bend+.011f*b*shim)+V{0,0,temper+.018f*shim});
                        bow*=.29f;
                    }
                }
                n=unit(n+(side*(a*(1-b*b))+V{0,0,b*(1-a*a)})*bow);
                rough=.053f;
                metal=.28f;
                if(cam[25]<0){
                    float streak=noise(u*f[20]*17.f,v*f[21]*1.6f);
                    n=unit(n+side*(.0048f*streak)+V{0,0,.0041f*noise(a*13,b*5)});
                    rough+=.061f*sat(streak+.15f);
                }
            }
            if(k>=34&&k<=37){
                // Light-emitting panels. The RGB planes contain radiance,
                // not a display-referred image. Resolve individual modules.
                int layer=16+(k-34)*3;
                int idx=layer*512*512+(int)(sat(v)*511)*512+(int)(sat(u)*511);
                V led={atlas[idx],atlas[idx+512*512],atlas[idx+2*512*512]};
                float a=u*f[20]/.64f,b=v*f[21]/.48f;
                float edge=fminf(fabsf(wrap(a)-.5f),fabsf(wrap(b)-.5f));
                float block=fract2(floorf(a),floorf(b));
                float edgeLight=sat(1.f-50.f*edge)*sat(1.f-hit.t*.011f);
                // Keep red and blue lettering visible next to the white LEDs.
                float peak=fmaxf(led.x,fmaxf(led.y,led.z));
                float panel=fract2(floorf(a)+k*83,floorf(b));
                // A louvred module loses flux first at high vertical angles.
                // The upper row of hoods aims a few degrees below the horizon.
                float facing=sat(-dot(r,n)+.116f*r.z);
                float rolloff=sq(1.f-facing);
                float louvre=fmaxf(.16f,(k==35?.84f:1.118f)-.52f*rolloff-.71f*sq(r.z-.13f));
                float drive=.91f+.158f*block+.081f*(panel-.5f);
                // On the opal backlit panel the moulded red letters
                // project in front of the white diffuser.
                if(k==35){
                    float depth=sat(2.5f*(led.x-1.43f*led.y));
                    drive*=.87f+1.14f*depth;
                }
                // Uneven sealing at cabinet joints and cooler replacement
                // cabinets break up the white point, even along a bright edge.
                float seam=1.f-edgeLight*(.31f+.45f*panel);
                V point=panel>.96f?V{.902f,1.02f,1.17f}:V{1.f,1.f,1.f};
                // A small background current persists under dark artwork.
                e=(led*point+splat(.003f))*(drive*seam*louvre/(1.f+.017f*peak));
                c=splat(.028f);rough=.245f;
            }
            if(k>=20&&k<=33){
                float a=atlas[(k-20)*512*512+(int)(sat(v)*511)*512+(int)(sat(u)*511)];
                float edge=fminf(fminf(u,1-u),fminf(v,1-v));
                float boxLight=(.84f+.31f*fract2(k*33,1)+.088f*cosf(u*25)+.047f*noise(v*3,u*18))*(.63f+.37f*sat(edge*27));
                e=blend(c,e,a)*(boxLight*(k>=32?.56f:1.f));
                if(k==32&&cam[25]<0){
                    // Illumination of a guide panel by two
                    // asymmetric floodlights. The reflective lettering
                    // loses its head-on return as we go underneath.
                    float x=4.552f*u,h=2.168f*(1.f-v);
                    float footprint=1.f/(.47f+.38f*h);
                    float a1=expf(-sq((x-1.002f)*footprint));
                    float a2=expf(-sq((x-3.947f)*footprint));
                    float beam=(a1+.81f*a2)/(1.f+.64f*sq(h-.47f));
                    float dent=noise(11.f*x,2.f*h);
                    float gasket=sat(1.f-155.f*fabsf(wrap(x/1.138f+.5f)-.5f));
                    float dirt=sat(.49f*dent+.51f*noise(73.f*x,h)-.17f);
                    float retro=sq(sat(-dot(n,r)));
                    float ink=.94f+.08f*noise(x,3.f*h)-.52f*dirt-.31f*gasket;
                    e=blend(c,e,a)*ink*(.072f+.84f*beam+retro*(.41f+.25f*a));
                }
                c=splat(.06f);rough=.3f;
            }
            if(k>=10&&k<=13){
                float sy=v*fmaxf(1,roundf(f[21]/3.3f)), sx=u*fmaxf(1,roundf(f[20]/1.55f));
                int i=(int)sx,j=(int)sy,seed=(int)f[22];
                float x=wrap(sx),y=wrap(sy);
                float dx=fminf(x,1-x);
                // Vary tenant widths, vacancies and blind heights by floor.
                float tenant=fract2(j+913,seed-143);
                int unitSize=k==13?2:2+(int)(tenant*5.f);
                int suite=(i+(int)(fract2(seed+11,j)*unitSize))/unitSize;
                float group=fract2(suite+seed,j);
                float occupied=fract2(suite-seed,719+j);
                float tint=fract2(suite+seed,j+351);
                float room=fract2(i+seed,j+135);
                float floor=fract2(j,seed);
                float m0=k==12?.208f:(k==10?.10f:.074f);
                float m1=k==11?.82f:k==13?.76f:.72f;
                bool inner=dx>.025f&&y>m0&&y<m1;
                bool on=occupied*.58f+floor*.32f+room*.1f>(k==10?.42f:k==12?.51f:k==13?.63f:.50f);
                if(inner){
                    // Trace a room behind the glazing. The panel basis is common
                    // to both triangles, so parallax is continuous across the seam.
                    V axis=turn(unit(f[19]==1?load(f+3):load(f+3)-load(f+6)),obj[6],obj[7]);
                    float cosRay=fmaxf(.077f,-dot(r,n));
                    float ux=dot(r,axis)/cosRay,vy=-r.z/cosRay;
                    float width=k==13?3.10f:6.2f;
                    float u0=wrap(sx*1.55f/width)*width,v0=(y-m0)*3.3f;
                    float ht=(m1-m0)*3.3f;
                    float side=(ux>=0?width-u0:u0)/fmaxf(.001f,fabsf(ux));
                    float horiz=(vy>=0?ht-v0:v0)/fmaxf(.001f,fabsf(vy));
                    float dep=fminf(4.15f,fminf(side,horiz));
                    float xx=u0+dep*ux,yy=v0+dep*vy;
                    float furniture=0;
                    float use=fract2(suite+seed*2,j+71);
                    float level=(.10f+.51f*room+.37f*floor)*(.62f+.705f*use);
                    if(dep==horiz){
                        level*=vy<0?1.12f:.18f;
                        float grid=use>.61f?1.55f:2.72f;
                        float module=wrap(xx/grid+tenant);
                        float strip=wrap(dep*(.34f+.38f*group)+tenant);
                        if(vy<0&&fabsf(module-.5f)<(tint<.35f?.045f:.32f)&&fabsf(strip-.5f)<(tint<.35f?.33f:.055f))
                            level+=use>.12f?1.39f+5.8f*group:0.f;
                    }else{
                        level*=.19f+.55f*sat(1-yy/ht);
                        if(dep==side&&wrap(dep*1.3f)<.045f)level*=.20f;
                    }
                    float tx=u0+.46f*ux,ty=v0+.46f*vy;
                    if(use>.37f&&ty>ht-.43f&&wrap(tx*(1.16f+.43f*use))<.74f)furniture=.87f;
                    if(use<.25f&&ty>ht*.47f&&wrap(tx*.91f+use)<.46f)furniture=.93f;
                    if(fabsf(ty-ht*.61f)<.17f&&fabsf(wrap(tx*.81f)-.56f)<.18f&&room>.46f)furniture=.82f;
                    level*=1-furniture;
                    if(room<.28f||k==13){
                        float fold=.72f+.18f*cosf(x*33)+.10f*cosf(x*74);
                        if(x<.19f+room*.48f||x>.7f+group*.26f)level=.25f*fold;
                    }
                    // A partially dropped roller blind conceals the ceiling lights.
                    float drop=.08f+.86f*fract2(suite+seed*3,j+321)+.15f*(room-.5f);
                    if(use>.56f&&(y-m0)<drop*(m1-m0)){
                        level=(.051f+.15f*level)*(.89f+.11f*cosf(y*79));
                    }
                    V illuminant=blend(V{1.38f,.837f,.424f},V{.68f,.94f,1.17f},tint);
                    if(cam[25]<0){
                        // Louvres and partition reveals break the repeating
                        // rows of light panels, especially at oblique angles.
                        float shade=fract2(seed-i*5,j+22);
                        float slat=sat(1.2f-hit.t/(.127f*cam[15]));
                        if(shade>.55f&&y<.36f+group*.36f)
                            level*=.50f+.28f*slat*cosf(182.f*y+room);
                        if(dx<.052f&&shade<.45f)level*=.16f;
                        float reveal=sat((cosRay-.096f)*2.9f);
                        level*=.55f+.45f*reveal;
                        // Light leaking from the corridor varies by tenancy.
                        // Keep consecutive bays coherent behind the blinds.
                        float spill=fract2(suite+seed+61,j+28);
                        level*=.27f+1.20f*spill;
                        if(spill<.29f)illuminant=illuminant*V{.74f,.95f,1.29f};
                        if(spill>.86f)illuminant=illuminant*V{1.12f,.98f,.85f};
                        if(k!=13&&tenant>.48f){
                            // Fluorescent tubes and the cool monitor light
                            // remaining in offices with half the banks off.
                            illuminant=blend(illuminant,V{.66f,1.052f,1.24f},.67f);
                            level*=.62f+.65f*group;
                        }
                    }
                    if(!on||use<.122f)level=room>.87f?.022f+.063f*floor:.0005f;
                    else level*=.43f+2.21f*occupied*occupied;
                    if(on&&use>.122f&&cam[25]<0&&dep>.78f){
                        // A second partition in the depth of the room. Offset
                        // its frame, desk lamps and computer screens in metres.
                        float a=.78f+.71f*tenant;
                        float x2=u0+ux*a,y2=v0+vy*a;
                        if(dep>a&&k!=13&&group>.17f){
                            float pitch=1.23f+.46f*tenant;
                            float fx=wrap((x2+2.7f*group)/pitch);
                            float fy=y2/ht;
                            if(fx<.033f||fabsf(fy-.71f)<.025f)level*=.22f;
                            if(fx>.16f&&fx<.50f&&fy>.45f&&fy<.64f&&use<.73f){
                                level*=.09f;
                                if(tint<.34f){
                                    level+=.75f*room;
                                    illuminant=V{.54f,1.04f,1.51f};
                                }
                            }
                            // An occupant crosses behind the glass. Cull
                            // outside the room to avoid wrapping at a jamb.
                            float px=x2-(group*width+(cam[2]-1.f)*(.24f+.47f*tint));
                            float py=ht-y2-1.25f;
                            if(floor<.68f&&fabsf(px)<.32f){
                                float lean=px+py*.12f;
                                float head=sq(lean/.105f)+sq((py-.31f)/.147f);
                                float coat=sq(px/.23f)+sq((py+.21f)/.441f);
                                if(head<1.f||coat<1.f)level*=.061f;
                            }
                        }
                    }
                    // Bright ground-floor rooms and recessed displays share
                    // the same fluorescent colour as their lit ceilings.
                    float shop=cam[25]<0?sat((lateral(p)-5.f)*.27f)*sat((26.f-p.z)*.088f):0.f;
                    e=e*illuminant*(level*(1.f+1.46f*shop));
                    c=c*.23f;
                    rough=.067f;
                    n=unit(n+V{.013f*(room-.5f),.003f*floor,.009f*(x-.5f)});
                }else{
                    e=splat(0);
                    rough=.54f;
                    c=c*(.63f+.18f*floor+.12f*noise(sx*5,sy*2));
                }
            }
        }
        return {c,e,n,rough,metal,k};
    }
    D V lampDelta(const float *l,V p)const{
        return load(l)+V{l[8]*time,l[9]*time,0}-p;
    }
    D float beamWeight(V l,float type,float d2)const{
        // l points *toward* the emitter. Use a dipped beam with the higher
        // shoulder on the left, horizontal hot spot and a soft penumbra.
        if(type==1)return sat(l.z*1.22f);
        if(type==0)return sq(sat(l.y*1.12f))*(.018f+.982f*sat((d2-.84f)/3.75f));
        if(type==3)return .18f+.82f*sat(fabsf(l.x)+.48f*l.y);
        float yaw=type==2?0:type-5.f;
        float across=-l.x-l.y*yaw;
        float forward=l.x*yaw-l.y;
        if(forward<=.25f)return 0;
        float cut=.014f-.108f*sat((-across-.055f)*2.31f);
        float penumbra=sat(.47f+38.f*(l.z-cut));
        float axis=1/(1+sq(across*3.4f)+sq((l.z-.059f)*8.15f));
        float nose=sat((.39f-l.z)*5.3f);
        // Low, wide secondary lobe from the reflector. It illuminates the
        // bottom of the crash barrier but falls off below the line of sight.
        float skirt=sat(l.z*34.f+.30f)*sat((.114f-l.z)*19.f);
        float shoulder=type==2?.81f*skirt*sat((fabsf(across)-.13f)*5.f):0.f;
        return sat((forward-.25f)*1.87f)*nose*(.011f+.10f*axis+penumbra*(.122f+1.72f*axis)+shoulder);
    }
    // Keep a single copy of the light and shadow loop across the
    // dashboard, cabin reflection and exterior passes on HIP.
#if defined(__HIP_DEVICE_COMPILE__)
    __device__ __attribute__((noinline))
#else
    D
#endif
    V shadeSimple(const Surface &s,V p,V ray,float occ)const{
        V skyTint=blend(V{.019f,.021f,.026f},V{.082f,.096f,.122f},sat(.45f+.55f*s.n.z));
        V light=skyTint, spec={};
        bool cabin=s.k==5||(p.y<1.2f&&fabsf(p.x)<1.5f);
        if(p.z<(cam[25]<0?35.f:21.f)&&fabsf(lateral(p))<(cam[25]<0?39.f:22.f)){
            for(int i=0;i<(int)cam[19];i++){
                const float *l=lights+10*i;
                V delta=lampDelta(l,p);
                float d2=dot(delta,delta);
                bool board=cam[25]<0&&l[7]==3;
                bool reflector=s.k==39&&l[7]==2;
                if(d2>(board?3481.f:reflector?4225.f:1000.f))continue;
                V dir=delta*rsqrtf(.00001f+d2);
                float angle=sat(dot(dir,s.n));
                if(angle<=0)continue;
                float beam=beamWeight(dir,l[7],d2);
                if(board&&s.k==6)beam*=p.z<1.28f?2.82f:.64f;
                if(board&&(s.k==15||s.k==16||s.k==18||s.k==14)){
                    // Vertical returns catch the broad light of the signs
                    // across the street, strongest on outward-facing fins.
                    beam*=1.f+1.33f*sat(s.n.x)*sat((30.f-p.z)*.06f);
                }
                if(l[7]==3&&(s.k==15||s.k==16||s.k==6))beam*=1.87f;
                if(board){
                    // Awnings and party walls block the strongest sign
                    // samples. Fade out the visibility test for weak
                    // sources so a moving reflection does not pop.
                    bool wall=(s.k==0||s.k==15||s.k==16||s.k==18);
                    float source=fmaxf(l[3],fmaxf(l[4],l[5]));
                    if(wall&&d2<961.f&&p.z>1.15f&&p.z<26.f&&d2>1.f&&fabsf(lateral(p))>5.72f){
                        float flux=angle*beam*source/(d2+sq(l[6]));
                        float shadow=sat((flux-.013f)*61.f)*sat((961.f-d2)*.005f);
                        if(shadow>0&&intersect(p+s.n*.002f,dir,sqrtf(d2)-.086f,true).tri>=0)
                            beam*=1.f-.93f*shadow;
                    }
                    // The curved street exposes the sides of adjacent shops.
                    // For short paths the area source spans the window reveals.
                    float spill=1.43f+4.66f*sat((p.z+1)*.39f);
                    float exterior=sat((lateral(p)-6.f)*.30f);
                    float frontage=exterior*sat((32.f-p.z)*.073f);
                    spill*=1.f+frontage*(1.09f+1.54f*sat(-s.n.x));
                    beam*=spill*sat(2.6f-d2*.00074f);
                }
                if(cabin){
                    if(l[7]==2)continue;
                    if(l[7]==1)beam*=sat((dir.y-.47f)*5.3f);
                    if(cam[25]<0&&s.k==5&&(l[7]==1||board)){
                        // The roof and the header occlude sources above
                        // the sloping glass. Separate this from stop lights
                        // that pass low over the scuttle during braking.
                        float forward=p.y-time*cam[26]+(.36f+sat(1.08f-p.z))*dir.y/fmaxf(.19f,dir.z);
                        float aperture=sat((forward-.16f)*2.75f);
                        beam*=(board?.55f:.86f)*(.21f+.79f*aperture);
                    }
                    if(cam[25]<0&&l[7]==0&&p.y<1.02f){
                        // The scuttle blocks light below the windscreen.
                        // A finite stop lamp subtends a wide angle at the
                        // end of the take. Integrate across its height.
                        float reach=(.94f-p.y+time*cam[26])/fmaxf(.07f,delta.y);
                        float clearance=p.z+reach*delta.z-.91f;
                        float through=sat(.5f+clearance/(.024f+.128f*sat(reach)));
                        beam*=.08f+.61f*through*through*(3.f-2.f*through);
                    }
                }
                if(beam<=0.f)continue;
                if((l[7]==2||l[7]>3)&&(d2<181.f||reflector)&&beam>.04f){
                    Hit caster=intersect(p+s.n*.0012f,dir,sqrtf(d2)-.15f,true);
                    if(caster.tri>=0)beam*=.03f;
                }
                if(l[7]==1 && d2<177.f && angle>.08f && beam>.12f){
                    Hit shadow=intersect(p+s.n*.0012f,dir,sqrtf(d2)-.09f,true);
                    if(shadow.tri>=0)beam*=.13f;
                }
                // The low beams are calibrated for the far field. A finite
                // projector footprint limits irradiance at bumper distance.
                float footprint=l[7]==2?5.5f:0.f;
                V power=load(l+3)*(beam/(d2+l[6]*l[6]+footprint));
                if(reflector){
                    // A microprism sends a narrow cone back toward the
                    // projector. Eye and lamps are separated so a nearby
                    // delineator rolls off rapidly when passing the car.
                    float offset2=dot(dir+ray,dir+ray);
                    float gain=240.f*angle*sat((4225.f-d2)/1850.f)/sq(1.f+offset2*294.f);
                    if(cam[25]<0&&p.z<.04f)gain*=.116f;
                    spec=spec+s.c*power*gain;
                }
                if(l[7]==2&&s.k==6){
                    power=power*(cam[25]<0?V{1.16f,1.08f,.91f}:V{2.55f,4.71f,5.21f});
                }
                // A short throw only illuminates small patches on the paint.
                // Soften the near-field overlap of the two lamp cones and
                // retain their specular images on the lacquer below.
                float diffuse=1.f;
                if(cam[25]<0&&l[7]==2){
                    float close=1.f-sat((d2-9.f)/39.f);
                    if(s.k==3)diffuse-=close*(.83f+.087f*sat(1-2*p.z));
                    if(s.k==9)diffuse-=close*.44f;
                    if(s.k==0||s.k==1){
                        // The lower edge of the projector beam has a soft
                        // penumbra. Avoid a horizontal cutoff through a wheel.
                        float low=sat((.49f-p.z)*4.65f);
                        float shadow=low*low*(3.f-2.f*low);
                        diffuse-=close*.55f*shadow;
                        // Limit the diffuse response of the rolled metal
                        // exhaust lip, keeping its narrow specular return.
                        if(s.k==0)diffuse*=1-.95f*s.metal*shadow;
                    }
                }
                light=light+power*(angle*diffuse);
                V halfway=unit(dir-ray);
                float cs=sat(dot(halfway,s.n)),a2=fmaxf(.002f,sq(sq(s.rough))+.27f*sq(l[6])/(1+d2));
                float ndf=a2/fmaxf(.000005f,sq(1+cs*cs*(a2-1)));
                float sheen=s.k==3?.015f:s.k==4?.012f:.0041f;
                if(cam[25]<0&&l[7]==2&&s.k==3){
                    // The broad projector is resolved at bumper distance.
                    // Limit the hot core to preserve the shape of the panel.
                    sheen*=.021f+.43f*sat((d2-2.f)*.059f);
                }
                spec=spec+power*(ndf*sheen*angle);
            }
        }
        if(cam[25]<0&&p.z>1.3f&&p.z<33.f&&lateral(p)>6.f&&s.k<20){
            // Multiple returns inside the street canyon soften the
            // first-bounce shadows but preserve the dark underside of eaves.
            float below=sat((30.f-p.z)*.062f);
            float opening=sat(.49f-.42f*s.n.x+.34f*s.n.z);
            float window=s.k>=10&&s.k<=13?1.f:0.f;
            light=light+V{.128f,.157f,.19f}*(opening*below*(.23f+.77f*occ)*(1.f-.62f*window));
        }
        // The high kick-up of the low beams cuts off at the shoulder.
        if(p.z<1.17f && fabsf(lateral(p))>1.9f && fabsf(lateral(p))<4.89f){
            float factor=.48f+.52f*sat(p.z*.92f);
            light=light*factor;spec=spec*factor;
        }
        if(cabin){
            light=light*.85f+V{.038f,.045f,.056f};
            spec=spec*.71f;
            if(s.k==40){
                // The wheel shades the palm. Warm forward scatter around
                // the edges is most visible under grazing dashboard light.
                float edge=sq(1.f-sat(-dot(s.n,ray)));
                float up=sat(.57f+.55f*s.n.z);
                light=light*(.46f+.53f*up)+V{.032f,.016f,.012f}*(edge+.32f);
                // The cool instrument cluster lights the underside of the fingers.
                float rim=sat(.42f-.39f*s.n.x+.27f*s.n.y-.43f*s.n.z);
                light=light+V{.019f,.032f,.054f}*(.23f+.88f*rim);
                // Warm, diffuse transmission across the thin edge of the
                // thumb. Keep the wider dorsal skin subdued.
                float tangent=sq(sat(1.16f+dot(s.n,ray)));
                float skin=sat((s.c.x-s.c.y)*6.1f);
                light=light*V{1.f,.936f,.914f}+V{.056f,.019f,.010f}*(tangent*skin);
                // Keep the light attached to the speedometer during exposure.
                float panelZ=cam[25]<0?.855f:.879f;
                V key=unit(V{.128f,.662f+time*cam[26],panelZ}-p);
                float cover=sat((.36f-s.rough)*13.f);
                float strip=sat(dot(unit(key-ray),s.n));
                float sheen=1.f/sq(1.f+(.98f+.2f*cover)*(1.f-strip)*26.f);
                spec=spec*(.84f+.77f*edge)+V{.0017f,.0022f,.0025f}*(rim*edge);
                spec=spec+V{.012f,.017f,.021f}*(sheen*(.26f+1.37f*cover));
                light=light*(.78f+.31f*up)+V{.012f,.019f,.031f}*(.18f+.82f*sat(-s.n.x));
            }
            if(cam[25]<0&&s.k==5){
                // Light admitted by the windshield and the side apertures
                // mainly falls on the grain of the horizontal stitched pad.
                float open=sat(s.n.z*.73f+.22f);
                float hood=sat((.42f-p.x)*14.f)*sat((p.y-time*cam[26]-.42f)*8.f);
                light=light*V{1.13f,1.11f,1.071f}*(.91f+.95f*open)+V{.115f,.122f,.123f}*open;
                light=light*(1.f-.37f*hood+.62f*open*open);
                spec=spec*(.79f+1.46f*open)*(1.f-.18f*hood);
                // Narrow grazing lobe from the protective urethane skin,
                // strongest where a panel rolls over a raised seam.
                float rim=1-sat(-dot(s.n,ray));
                float clear=fifth(rim)*sat(1.38f-s.rough);
                spec=spec+light*(.060f*clear*open);
                // Under the padded brow the shallow sky aperture admits
                // little diffuse fill. The leather still catches lamp rims.
                float visor=sat((.995f-p.y+time*cam[26])*1.35f)*open;
                // Broad sky illumination on the top pad. The moulded brow
                // and the edge of the A pillar leave the recessed vents dark.
                float pad=sat((p.y-time*cam[26]-.51f)*6.8f)*sat((p.z-.78f)*11.f);
                float skyView=pad*sat((.52f-p.x)*7.7f)*sat(.99f+.34f*s.n.y)*open;
                light=light+V{.235f,.244f,.259f}*skyView;
                float sweep=skyView*sq(sat(1.f+dot(s.n,ray)));
                spec=spec+V{.0042f,.0046f,.0051f}*sweep;
                light=light*((.84f-.28f*visor)*cam[65]);
                spec=spec*((.91f-.14f*visor)*cam[65]);
            }
        }
        if(cam[25]<0&&s.k==0&&s.metal>.31f&&p.z<1.15f&&lateral(p)>5.41f){
            // The outward face of the guard rail is shielded by its rolled lips.
            float open=sat(.23f+.75f*s.n.z+.48f*sat(4.5f*(p.z-.88f)));
            light=light*(.29f+.55f*open);
            spec=spec*(.45f+.43f*open);
        }
        if(cam[25]<0&&s.k==6&&p.z<1.25f&&lateral(p)<-5.15f){
            float angle=sat(s.n.x+.53f*s.n.z);
            light=light+V{.158f,.153f,.139f}*(angle*sat(1.47f*p.z+.12f));
        }
        return s.e+(s.c*light*(1-.74f*s.metal)+spec*(.4f+s.metal))*occ;
    }
    // This path is shared by the body, road, glass and window rays.
    // Compiling a single copy keeps interactive shader edits inexpensive.
#if defined(__HIP_DEVICE_COMPILE__)
    __device__ __attribute__((noinline))
#else
    D
#endif
    V secondary(V p,V dir,float rough,float rx,float ry,float litReturn=0.f)const{
        V tangent=unit(cross3(dir,fabsf(dir.z)<.9f?V{0,0,1}:V{1,0,0}));
        dir=unit(dir+(tangent*rx+cross3(dir,tangent)*ry)*rough);
        Hit b=intersect(p,dir,220.f);
        V skyColor=sky(dir);
        if(b.tri==-1)return skyColor;
        float film=1.f;
        if(b.tri==-2){
            if(cam[25]>=0||p.z<.05f||p.z>3.1f)return {.018f,.022f,.028f};
            // Door clearcoat sees the wet deck. Continue that ray through one
            // reflection to pick up the actual barrier, traffic and signs.
            V q=p+dir*b.t;
            float slope=noise(lateral(q)*8.f,(cam[20]+cam[25]*azimuth(q))*3.f);
            V deckNormal=unit(V{.018f*rx+.013f*slope,.022f*ry,1});
            film=.07f+.58f*fresnel(sat(-dot(deckNormal,dir)),1.333f);
            dir=refl(dir,deckNormal);
            p=q+V{0,0,.001f};
            b=intersect(p,dir,85.f);
            if(b.tri<0)return V{.013f,.016f,.021f}+sky(dir)*film;
        }
        V pos=p+dir*b.t;
        Surface other=surface(b,pos,dir);
        // Continue reflected rays through the sedan's lamp cover and
        // rear window. The geometry behind the lens resolves the individual
        // emitters, including the amber turn signal and high stop light.
        bool deck=p.z<.0015f;
        if(cam[25]<0&&b.inst==3&&other.k==4&&pos.z<1.55f){
            V start=pos-other.n*.0025f;
            Hit inner=intersect(start,dir,1.15f);
            if(inner.tri>=0&&inner.inst==b.inst){
                Surface lamp=surface(inner,start+dir*inner.t,dir);
                if(lamp.k==7||lamp.k==8||lamp.k==19){
                    other.e=lamp.e*V{.42f,.52f,.49f}*(.47f+.53f*sat(-dot(other.n,dir)));
                    other.k=lamp.k;
                }
            }
        }
        // The finite emitter below integrates the unresolved part of the lobe.
        float direct=(deck&&(other.k==7||other.k==8||(cam[25]<0&&other.k==19)))?
                     (cam[25]<0?.56f:.105f):1.f;
        V distant=other.e*direct+other.c*V{.12f,.13f,.145f};
        bool wheel=false;
        if(deck&&cam[25]<0&&b.t<35.f){
            // A wet patch sees the face of the passing car. Evaluate the
            // lighting there, including the lamp cut-off on the lower door.
            float type=objects[b.inst*12+11];
            wheel=type==-2.f;
            if(type>=0.f||wheel)litReturn=fmaxf(litReturn,sat((35.f-b.t)*.084f));
            // The strip of water beside the kerb sees the illuminated face
            // of the crash barrier and its rail at grazing incidence.
            if(other.k==6||other.k==14||other.k==16)
                litReturn=fmaxf(litReturn,sat((35.f-b.t)*.065f));
        }
        if(litReturn>0.f&&b.t<44.f&&other.k<19&&other.k!=4&&other.k!=7&&other.k!=8){
            // A lamp illuminating a wall or a rail must also appear in the
            // wall or rail's image on the passing car. Use the reflected
            // direction at that surface. Emissive radiance was counted above.
            V response=shadeSimple(other,pos,dir,1.f)-other.e;
            float peak=fmaxf(response.x,fmaxf(response.y,response.z));
            response=response*(1.f/(1.f+.091f*peak));
            if(wheel){
                // The road sees the same arch shading as a primary ray.
                float access=sat((pos.z-.004f)*12.7f);
                float arc=sat(pos.z*13.f)*sat((.39f-pos.z)*4.2f);
                response=response*((.21f+.12f*arc)*access);
            }
            // Blend distant hits back to the cheap ambient approximation.
            float nearHit=sat((44.f-b.t)*.0625f);
            distant=blend(distant,other.e*direct+response,nearHit*litReturn);
        }
        if(cam[25]<0&&p.z<.0015f&&other.k>=34&&other.k<=37){
            // Resolve emissive LED modules only within the water film's
            // specular footprint. Light from the rest of the panel scatters.
            float y=dot(distant,V{.239f,.646f,.115f});
            distant=blend(distant,splat(y),.32f)*(.27f+.53f*sat(1.55f-dir.z*4.75f));
        }
        return blend(skyColor,distant,expf(-.006f*b.t))*film;
    }
    D V rainSlope(float x,float y,float t,int salt)const{
        // A damped train of capillary waves following a drop on standing
        // water. The final crest dies before entering a neighbouring patch.
        float ix=floorf(x),iy=floorf(y);
        float seed=fract2(ix+salt,iy);
        float age=wrap(t*(2.78f+.53f*seed)+fract2(iy,ix+salt));
        float dx=x-ix-.5f-.31f*rand2((int)iy+17,(int)ix);
        float dy=y-iy-.5f-.31f*rand2((int)ix,(int)iy+salt);
        float r=sqrtf(dx*dx+dy*dy+.00001f);
        float u=r-.63f*age;
        float slope=cosf(93.f*u)*sat(1.f-9.3f*fabsf(u+.038f))*
                    sat((.42f-r)*12.f)*sat(age*13.f)*(1.f-age);
        return V{dx,dy,0}*(slope/r);
    }
    D V asphalt(V p,V ray,float distance,float rx,float ry)const{
        float theta=azimuth(p);
        float x=lateral(p),y=cam[20]+cam[25]*theta;
        // Milled aggregate, longitudinal compaction and repairs are anchored in metres.
        float gravel=noise(x*133,y*127)+.58f*noise(x*318,y*216);
        float tar=noise(x*13.2f,y*3.3f)+.51f*noise(x*44.f,y*25.f);
        float coarse=noise(x*1.18f,y*.63f)+.40f*noise(x*4.65f,y*1.76f);
        float lane=fabsf(x-3.45f*roundf(x/3.45f));
        float weave=noise(x*.41f,y*.104f);
        float track=lane-.79f+.079f*weave;
        float widthInv=4.82f;
        if(cam[25]<0){
            // Earlier vehicles drifted within their lane. A lateral shift
            // moves both tyres together, while the track widths vary.
            float mid=3.45f*roundf(x/3.45f);
            float wander=.113f*noise(mid*3.7f,y*.062f)+.054f*noise(mid,y*.22f);
            track=fabsf(x-mid-wander)-.788f+.042f*weave+.019f*coarse;
            // A sloping deck wets the two wheel paths independently.
            // Sample along the centre of each run so its edges stay continuous.
            float side=mid+copysignf(.79f,x-mid);
            widthInv+=1.27f*noise(13.6f*side,y*.135f)+.80f*weave;
        }
        float path=expf(-sq(track*widthInv));
        float rut=noise(28*x+.35f*coarse,.58f*y);
        float tracks=path*(.83f+.26f*rut+.21f*noise(x*48,y*.48f));
        float poolDepth=0;
        if(cam[25]<0){
            // Standing water spans several tyre widths just upstream of a
            // low spot. A crossfall moves its edge across the lane. Sample
            // the deck in metres so it stays put when the camera pitches.
            float station=y+.31f*x+.13f*coarse;
            float broad=noise(.29f*x+.19f*station+.13f*weave,.23f*station-.26f*x);
            float lip=noise(1.3f*x,.91f*station);
            poolDepth=sat(.32f+.72f*broad+.28f*lip+.13f*tar+.08f*gravel);
            float runoff=noise(x*1.74f+.23f*weave,y*.15f);
            float refill=sat(.49f+.30f*coarse+.71f*runoff+.12f*noise(x*7.3f,y*.18f));
            // Old wheel paths from different axles overlap and refill.
            // Keep their edges ragged. Only the car in front cuts a fresh
            // continuous channel, using the timed axle history below.
            float intact=sat(.64f+.35f*noise(7.f*x,y*1.89f)+.24f*tar+.21f*rut);
            tracks*=(.59f-.26f*refill)*(.31f+.69f*intact)*(1.f-.68f*poolDepth);
        }
        float resurfaced=sat(20.f*(.58f-fabsf(x-1.04f-.011f*coarse)))*sat(4*(.38f+noise(1,.088f*y)));
        float apron=noise(2.93f*x,.31f*y);
        // Water pools on long, shallow depressions alongside the tyre tracks.
        // Small stones protrude through a thin film in the wheel paths.
        float trough=noise(6.1f*x+.85f*weave,y*.21f);
        float head=(cam[25]<0?.506f:.526f)-.47f*tracks+.233f*coarse+.113f*tar+.092f*rut+.119f*resurfaced+.162f*apron+.17f*trough;
        float gutter=0, channel=0, wake=0, ridge=0, sheet=0, runnel=0;
        if(cam[25]<0){
            // Water between the tyre runs lies in long shallow depressions.
            // Resolve a rim at each side of a rut rather than averaging the
            // asphalt, bare aggregate and deep film into one rough material.
            float edge=fabsf(x)-4.09f+.068f*apron;
            gutter=sat(2.37f*edge);
            float flow=x+.018f*weave+.006f*tar;
            channel=noise(flow*22.5f,y*.27f)+.32f*noise(flow*84.f,y*1.19f);
            float bank=expf(-sq((fabsf(track)-.214f)*12.f));
            // Raised aggregate breaks through the film at the two wheel
            // paths. Longer sheets survive in the middle of the lane.
            float middle=sat((.65f-lane)*4.f);
            // Intermittent flat sheets bridge the aggregate. The crossfall
            // changes slowly with station and channels feed the gutter.
            // A shallow transverse gradient changes where the intact film
            // gives way to the tops of the stones. Rain fills the depressions
            // over metres. The last tyre paths shed water much more locally.
            float basin=noise(flow*1.53f+.12f*trough,y*.125f);
            float grade=noise(flow*.83f,y*.117f);
            float relief=.527f+.19f*basin+.11f*grade+.080f*trough+.039f*channel;
            sheet=sat((relief+.047f*middle+.35f*gutter-.12f*tracks-.408f)*3.87f);
            head+=.054f+.057f*channel+.092f*bank+.33f*gutter-.033f*tracks+.018f*middle;
            // A submerged wheel path returns as much of the low-angle
            // skyline as its neighbours. A fresh tyre pass below still
            // pushes water into two narrow ridges across the pool.
            sheet+=poolDepth*(.97f-sheet);
            head+=.24f*(sheet-.66f)+poolDepth*(.81f-head)*.82f;
            // Long drainage channels follow the deck, in metres. When
            // they fill, water hides the grain across a much wider area.
            float rivulet=noise(x*5.8f+.13f*trough+.034f*apron,y*.29f);
            float groove=noise(x*21.f+.21f*rivulet,y*.57f);
            float reliefBand=.68f*rivulet+.32f*groove;
            float level=.39f*(cam[63]-1.f)+.13f*reliefBand;
            head+=level;
            sheet=sat(sheet+level*1.45f);
            poolDepth=sat(poolDepth+level);
            // Water draining along an old tyre run overtops the grit over
            // many metres. Past traffic leaves the high crown between
            // the runs rough. The current axle history cuts the film below.
            float rutCentre=fabsf(track-.048f*apron+.019f*channel);
            float dipped=sat((.352f-.09f*grade-rutCentre)*5.6f);
            float flood=.22f+.33f*basin+.36f*grade+.36f*weave+.31f*poolDepth;
            runnel=sat(flood+.81f*dipped+.19f*gutter-.18f*middle-.084f*tar);
            head+=.44f*runnel*(.92f-head);
            sheet+=.82f*runnel*(.97f-sheet);
            float lag=(cam[30]-y)*.5f;
            if(lag>=0.f&&lag<12.f){
                // Interpolate lateral position and elapsed time at this
                // station along the merging car's previous rear axle path.
                int k=(int)lag;
                const float *pair=cam+31+2*k;
                float axis=pair[0]+(pair[2]-pair[0])*(lag-k);
                float age=pair[1]+(pair[3]-pair[1])*(lag-k)+time;
                float spread=.109f+.045f*age;
                float d=fabsf(x-axis)-.794f+.008f*tar+.009f*channel;
                float depth=sat(.31f+head)*sat(12-lag)*expf(-(1.95f+.73f*poolDepth)*age);
                wake=depth*expf(-sq(d/spread));
                ridge=depth*expf(-sq((fabsf(d)-spread-.05f-age*.16f)/(.067f+.14f*age)));
                // The tread displaces water once. The residual sheet
                // still reflects, with more slope variance at its edges.
                head+=(.14f*ridge-.29f*wake)*(1.f-.46f*poolDepth);
            }
        }
        runnel*=sat(1.f-1.67f*wake-.88f*ridge);
        float puddle=sat(5.6f*(head-.46f));
        float wet=sat(head+.057f);
        bool exitLane=cam[25]>0&&x<0&&y>40.f&&y<155.f;
        float broken=exitLane?(wrap((y-3.f)/4.5f)<.51f):(wrap((y+2.1f)/10)<.385f);
        // The left divider tightens near the overhead exit sign.
        // Anchor the pattern in road space, including the recessed marker.
        bool approach=cam[25]<0&&x<0&&x>-4.8f&&y>=-62.1f&&y<17.9f;
        float phase=approach?wrap((y+62.1f)/5.f):0.f;
        if(approach)broken=phase<.50f;
        float stud=0;
        float white=(lane>((exitLane||approach)?1.598f:1.65f)+.008f*gravel&&fabsf(x)<4.9f)?broken:0;
        if(fabsf(fabsf(x)-5.035f)<.094f)white=1;
        float stripe=y-48.4f;
        if(cam[25]>0&&stripe>=0&&stripe<14.6f&&lane<.67f&&x<1.62f&&x>-5.0f){
            float u=(x+(x< -1.72f?3.45f:0.f))/.67f*.5f+.5f;
            int row=(int)((1.f-stripe/14.6f)*511);
            white=atlas[(x< -1.72f?14:15)*512*512+row*512+(int)(sat(u)*511)];
        }
        white*=sat(.844f+.22f*gravel+.28f*tar+.24f*coarse-.32f*tracks);
        if(cam[25]<0){
            // One narrow reflector centred in the unpainted gap. Paired
            // patches either side of the stripe read as a continuous fork.
            float gap=approach?.5f*fabsf(phase-.75f):fabsf(wrap((y+.175f)/10.f)-.5f);
            if(fabsf(x)<4.8f)stud=sat((lane-1.667f)*140.f)*sat((.007f-gap)*530.f);
            float wear=sat(.78f+.27f*channel-.27f*gravel+.37f*noise(8.f*x,2.1f*y));
            if(fabsf(x)<4.8f)white=fmaxf(white*wear,stud);
        }
        float seam=sat(1-fabsf(x-1.51f-.04f*coarse)*72);
        float crack=sat(1-fabsf(x+1.23f+.11f*noise(y*4,x*.3f)+.17f*coarse)*103);
        float j=fabsf(wrap(y/22)-.64f);
        float bevel=.00081f+.00025f*noise(8*x,y*.7f);
        float joint=j<bevel?.11f:j<.00191f?.35f:j<.0031f?1.39f:j<.0076f?.61f+.32f*gravel:1.f;
        float rough=(.0049f+(.015f+.029f*(1-wet))*(1-.844f*puddle)+white*.012f+.007f*tracks)*cam[24];
        if(cam[25]<0){
            float flat=sheet*sat(1.22f-.73f*tracks);
            rough=rough*(.87f-.50f*flat)+cam[24]*(.0012f+.0037f*sat(tar))*(1-flat);
            // Nearby puddles break up the reflected letterforms. At a
            // grazing angle their long, shallow slopes remain coherent.
            float nearFilm=sat((-ray.z-.076f)*8.2f);
            // Across a wheel-polished strip, a thin layer follows the
            // exposed stone. Light only resolves an image on standing water.
            float gravelTop=sat(.71f+.39f*tar+.23f*gravel-.79f*sheet);
            rough*=.64f-.48f*sheet;
            rough+=.027f*ridge+.023f*wake+nearFilm*(.0012f+.009f*gravelTop);
            rough+=.0035f*gravelTop*sat(1.16f-wet);
        }
        // The exposed stones form a connected, jagged shoreline. A single
        // smoothness value smears bright lamps across both sides of this edge.
        float water=0,coat=0,chip=0,cut=0,span=0;
        if(cam[25]<0){
            // Boundaries of milled patches cross successive wheel runs.
            // The coarser shoulder holds less water than the compacted bed.
            float band=noise(3.8f*x+.11f*apron,1.27f*y+.64f*weave);
            float island=.54f*band+.37f*trough+.19f*coarse+.22f*tar;
            float run=y*.037f+.011f*x+.0008f*tar;
            float id=floorf(run);
            float cross=wrap(run)-.5f;
            float centre=rand2((int)id,801)*1.96f;
            float width=.102f+.053f*rand2((int)id,741);
            float border=fmaxf(fabsf(cross)-.128f-.07f*rand2((int)id,760),
                               fabsf(x-centre-.012f*tar)*.14f-width);
            cut=sat(1.f-fabsf(border)*184.f);
            chip=sat(.18f+1.76f*island+.51f*cut-.46f*poolDepth+.13f*gravel);
            float bed=.51f*tar+.26f*gravel+.28f*rut+.23f*apron+.53f*chip;
            float depth=.42f*sheet+.28f*poolDepth+.62f*wet-.05f*tracks;
            // The crown of the deck drains toward the edges. Separate
            // flooded areas from isolated wet aggregate at their boundary.
            float shallow=noise(2.22f*x+.07f*apron,y*.19f);
            float surfaceHeight=.55f+.285f*bed+.15f*shallow+.083f*trough;
            water=sat(.5f+2.84f*(depth-surfaceHeight));
            coat=water*sat(.43f+.76f*sheet-.21f*trough-.71f*ridge);
            rough=rough*(1.f-.56f*coat)+.012f*(1.f-water)*cam[24];
        }
        float a=noise(x*21,y*6)+gravel*.48f,b=noise(x*30,y*14)+.47f*gravel;
        float ripple=noise(x*5.5f,y*8.4f)*.0021f;
        // Narrow flow lines and a much shallower large-scale crossfall.
        float crown=.006f*sat(fabsf(x)/4.2f)*(x>0?1.f:-1.f);
        V n=unit({crown+(a+.75f*rx)*rough*.74f+ripple,(b+.73f*ry)*rough*.78f+.52f*ripple,1});
        if(cam[25]<0){
            // A level water surface damps the slope of the underlying deck.
            // Small travelling capillary waves remain on the smooth patches.
            float pool=sheet*sat(1.11f-.52f*tracks);
            float wave=noise(x*11.f+.11f*coarse,y*28.f-3.2f*cam[2]);
            float drop=sat(.63f+noise(x*4.f,y*3.4f-.87f*cam[2]));
            float ridges=noise(x*27.f+2.1f*apron,y*2.06f);
            float cross=sat(.73f+.29f*trough-.45f*sheet);
            float taper=sat((-ray.z-.041f)*12.f);
            float wavelet=noise(21.f*x+cam[2]*.37f,24.55f*y);
            V ring={};
            if(pool>.01f&&distance<35.f){
                float now=cam[2]+time;
                ring=(rainSlope(5.4f*x,5.4f*y,now,91)+rainSlope(x*7.3f+31,y*7.3f,now,417))*
                     (.067f*pool*sat(3.5f-distance*.10f));
            }
            float micro=cam[24]*(.56f+.44f*taper)*(.76f+.30f*trough+.13f*channel);
            n=unit(V{n.x*(1-.71f*pool)+.00061f*channel+.007f*ridges*cross+.0039f*wavelet,
                     n.y*(1-.43f*pool)*(.59f+.41f*taper)+(.0016f+.0031f*sat(-ray.z*3.f))*pool*wave*
                     (.52f+.78f*drop)+micro*(.0043f*ry+.0032f*wavelet),1}+ring);
        }
        if(cam[25]<0){
            // Parallel runs in the compacted deck form shallow, connected
            // ponds. Where they fill, the free surface spans the stones.
            float drift=x+.041f*weave+.005f*tar;
            float rutLevel=noise(2.85f*drift,.056f*y);
            float level=.23f+.90f*rutLevel+.29f*apron+.16f*trough+.46f*coat-.16f*chip;
            float pond=sat(level+.21f*channel+.16f*rut)*sat(.48f+.65f*water);
            span=pond*sat(1.22f-.96f*wake-.85f*ridge-.59f*white);
            float roll=.0015f*noise(x+.04f*apron,y*.61f);
            float crest=noise(8.2f*drift,43.f*y+1.7f*coarse-4.6f*(cam[2]+time));
            float swash=noise(19.f*x+.47f*trough,y*5.f-.71f*(cam[2]+time));
            float skim=sat((-ray.z-.055f)*9.f);
            float faceted=(.004f+.018f*chip+.014f*(1.f-water))*skim*cam[24];
            float churn=.013f*wake+.018f*ridge;
            float across=n.x+.0074f*swash+faceted*(.86f*rx+.42f*a);
            float along=n.y+(.019f-.012f*coat)*crest+faceted*(1.24f*ry+.64f*b);
            // The side of a runnel slopes back towards its wet centre.
            float slope=(1.f-.83f*span)*(1.f-.43f*coat);
            float shoulders=sat((1.f-span)*water)*sat(1.13f-.8f*coat);
            across+=shoulders*.028f*channel;
            along+=shoulders*(.029f*crest+.015f*ry);
            n=V{across*slope+roll+churn*swash,
                     along*slope+.60f*roll+churn*crest+(.0031f+.0065f*skim)*span*crest+.0025f*span*ry,1.f};
            // Distant wheel paths compress many crests into a narrow stripe.
            // Close to the eye the same sheet exposes individual wave fronts
            // moving across the full width of a reflected sign.
            float flatView=sat((.165f+ray.z)*10.f)*sat(.15f+.94f*water-.5f*tracks);
            float rippleHeight=sat((-ray.z-.048f)*12.f)*sat(.36f+.58f*water+.34f*span);
            n=unit(V{n.x*(1.f-.31f*flatView)+.014f*rippleHeight*swash,
                     n.y*(1.f-.46f*flatView)+rippleHeight*(.052f*crest+.023f*ry+.016f*swash),n.z});
            // A flooded run shields most of the broken surface. Resolve
            // a few isolated cross-waves and the transverse fall of the deck.
            float quiet=runnel*sat(.12f+.81f*water-.48f*white-.34f*chip);
            float chop=sat(.42f+.51f*coarse+.27f*trough+.19f*swash);
            quiet*=1.f-.64f*chop*skim;
            n=unit(V{n.x*(1.f-.73f*quiet)+quiet*(.31f*crown+.0018f*swash),
                     n.y*(1.f-.76f*quiet)+quiet*((.004f+.014f*skim)*crest+.005f*ry),n.z});
            // Rotate the longitudinal slopes with the tangent of the bend.
            n=turn(n,cosf(theta),-sinf(theta));
        }
        V reflected=refl(ray,n);
        reflected.z=fabsf(reflected.z);
        // Sideways glances read the transverse ripples across a rut.
        // A low camera looking along the road sees much narrower streaks.
        float footprint=.00071f;
        if(cam[25]<0){
            float cross=sat(fabsf(ray.x)*1.5f);
            // Crossfall and the edge of the water sheet spread an
            // inverted silhouette along the road, even in a side view.
            float broadside=sq(cross)*sat((-ray.z-.055f)*11.f)*(1.f-.86f*span);
            float crest=noise(12.2f*x+.7f*channel,2.15f*y);
            float fold=.53f*noise(31.f*x,1.28f*y)+.47f*trough;
            reflected=unit(reflected+V{.038f*fold,.067f*crest,.085f*crest+.044f*fold}*broadside);
            footprint+=broadside*(.031f+.055f*(1.f-coat))+.002f*(1.f-water);
        }
        float fall=sat(-ray.z),fres=fresnel(sat(-dot(ray,n)),1.333f);
        float occlusion=1,backwash=0,filmLoss=0;
        // An exterior rig replaces the first three interior slots with a
        // road vehicle, so its contact patches also occlude the wet deck.
        for(int j=objects[11]>=0.f?0:3;j+2<(int)cam[18];j++){
            const float *obj=objects+j*12;
            if(obj[11]<0)continue;
            V offset=turn(p-origin(obj),obj[6],-obj[7]);
            float rear=turn(origin(obj+12)-origin(obj),obj[6],-obj[7]).y;
            float front=turn(origin(obj+24)-origin(obj),obj[6],-obj[7]).y;
            float width=front>4.6f?.89f:.775f;
            if(cam[25]<0){
                // Tyres block incident light at the two *axles*. The floorpan
                // is raised, so its softer shadow recedes under the rear lip.
                float aft=fminf(rear,front),fore=fmaxf(rear,front);
                float x=fabsf(offset.x);
                float patch=fminf(fabsf(offset.y-aft),fabsf(offset.y-fore));
                float track=j==6?.746f:front>4.6f?.884f:.792f;
                float tyre=expf(-sq((x-track)*7.3f)-sq(patch*5.3f));
                // Water is displaced beneath the contact patch. A thin,
                // broken film refills from the shoulders behind each tyre.
                float aftGap=aft-offset.y,foreGap=fore-offset.y;
                float gap=aftGap>-.06f?aftGap:foreGap;
                float wake=sat(1.f-gap*.18f)*sat(1.f+gap*6.f);
                float tread=sat((.228f-fabsf(x-track))*10.f);
                filmLoss=fmaxf(filmLoss,.94f*tyre+.42f*sat(wake)*tread*(.8f+.39f*trough));
                float well=expf(-sq((x-track)*4.94f)-sq(patch*2.56f));
                // Raised centre tray admits light from behind the car. At
                // either side the tyres block that light before the bumper
                // does. This gives a shorter, softer shadow between tyres.
                // The low beam can reach below the bumper but the tyre
                // stops it. Scale the exposed strip with the distance to
                // the following headlamps and the lift of the lead car.
                float gapLight=sat(1.f-sq(x*1.51f));
                float lip=fmaxf(.09f,.169f+obj[5]);
                float reach=sat((obj[4]-2.34f)*lip*1.48f);
                float edge=.39f+(.14f+.51f*reach)*gapLight;
                float dz=fmaxf(edge-offset.y,0.f)+fmaxf(offset.y-fore-.22f,0.f);
                float under=expf(-sq(dz*2.28f)-sq(fmaxf(x-.59f,0.f)*4.21f));
                float shoulder=expf(-sq((x-track)*5.33f)-sq((offset.y-aft+.27f)*1.69f));
                occlusion*=(1.f-.85f*under)*(1.f-.99f*tyre)*(1.f-.95f*well)*(1.f-.96f*shoulder);
                backwash+=(.26f+.68f*gapLight*reach)*expf(-sq(offset.y-.44f)*6.57f-sq(x*1.52f));
                j+=2;
                continue;
            }
            float ax=fmaxf(fabsf(offset.x)-width,0.f);
            float ay=fmaxf(fabsf(offset.y-.5f*front)-.5f*front-.04f,0.f);
            occlusion*=1-.69f*expf(-ax*ax*17-ay*ay*13.8f);
            // Wet asphalt under the lip picks up diffuse light spilling through
            // the gap. Keep the wheel contact patches occluded separately.
            backwash+=expf(-sq(offset.y-.085f)*1.8f-sq(offset.x*1.86f));
            float ty=fminf(fabsf(offset.y-rear),fabsf(offset.y-front));
            // Extend the contact penumbra to the low trailing edge of the valance.
            float lip=fmaxf(.165f-offset.y,0.f)+fmaxf(offset.y-rear,0.f);
            occlusion*=1-.82f*expf(-sq((fabsf(offset.x)-width)*6.67f)-sq(lip*4.15f));
            occlusion*=1-.99f*expf(-sq((fabsf(offset.x)-width)*5.2f)-sq(ty*3.78f));
            j+=2;
        }
        // Rough slopes at the edges of a fresh track obscure wheel
        // detail. Evaluate this before tracing the specular return.
        footprint+=.104f*sat(filmLoss);
        V mirror=secondary(p+V{0,0,.001f},reflected,footprint,rx,ry);
        // Bound rare isolated lamp hits. Direct highlights below integrate their footprint.
        mirror=V{fminf(3.3f+4.f*coat,mirror.x),fminf(3.2f+4.f*coat,mirror.y),fminf(3.1f+4.f*coat,mirror.z)};
        V lambert={.12f,.14f,.17f},glitter={},returned={};
        for(int i=0;i<(int)cam[19];i++){
            const float *l=lights+10*i;
            V delta=lampDelta(l,p);
            float d2=dot(delta,delta);
            if(d2>(cam[25]<0&&l[7]==3?7225.f:2000.f))continue;
            V L=delta*rsqrtf(.00001f+d2);
            float beam=beamWeight(L,l[7],d2);
            if(cam[25]<0&&l[7]==3)beam*=sat(2.89f-d2*.0004f);
            if(beam<=0)continue;
            V flux=load(l+3)*(beam/(d2+sq(l[6])));
            if(l[7]==2||l[7]>3){
                if(beam>.25f && d2<273.f && intersect(p+V{0,0,.005f},L,sqrtf(d2)-.07f,true).tri>=0)flux=flux*.045f;
                flux=flux*(cam[25]<0?.505f:.42f);
                if(cam[25]<0&&white>0){
                    // Glass beads return the incident beam towards its source.
                    // Use the occluded lamp and the actual viewing direction.
                    float miss=fmaxf(0.f,1.f+dot(ray,L));
                    float backscatter=sq(1.f/(1.f+136.f*miss));
                    returned=returned+flux*(backscatter*L.z);
                }
            }
            if(cam[25]<0&&l[7]==3){
                // Finite soft sources for the light scattered out of the
                // coherent sign reflection. An up-slope tilts the ray twice
                // as much as a transverse slope at grazing incidence.
                float u=L.x*ray.y-L.y*ray.x;
                float v=L.z+ray.z;
                float angular=l[6]*rsqrtf(d2+.01f);
                float across=.56f*angular+.0064f+.31f*rough;
                float along=angular+.170f+rough*2.24f;
                float energy=1.f/(1.f+sq(u/across)+sq(v/along));
                float integral=fres*sq(energy)/(.001f+across*along);
                float spread=.103f+.413f*sat(1.86f-fall*9.1f);
                V broad=blend(flux,splat(dot(flux,V{.266f,.638f,.096f})),.51f);
                // A smooth pool already resolves the sign in the traced ray.
                glitter=glitter+broad*(integral*spread*(.73f-.50f*coat));
                flux=flux*.94f;
            }
            lambert=lambert+flux*(L.z*(cam[25]<0&&l[7]==1?.47f:1.f));
            // The exterior lens can look back into an approaching low beam.
            // Gate that lobe along the viewing ray, not the lane direction.
            bool projector=cam[25]<0 && l[7]>3;
            if(projector ? dot(delta,ray)<=0 : (l[7]>=2||delta.y<=0))continue;
            // Anisotropic specular lobe around the half vector. The inverse
            // distance angular size of the emitter widens the reflection nearby.
            V halfVector=unit(L-ray);
            float radius=l[6]*rsqrtf(d2+.03f);
            // Project a rectangular emitter onto the half-vector slopes.
            // At grazing incidence the transverse extent grows with
            // 1/|L-ray|, unlike the longitudinal extent.
            float width=l[7]==0?.57f:.31f;
            float extent=radius*rsqrtf(dot(L-ray,L-ray)+.001f);
            float across=.012f+extent*width+rough*.61f;
            float along=.028f+radius*.34f+rough*1.3f;
            if(cam[25]<0&&l[7]==0){
                // Rotate to the view azimuth, then integrate across the
                // projected LED strip. A point lobe with the same energy
                // makes a false vertical hot spot midway along the strip.
                V h=halfVector-n;
                float u=h.x*ray.y-h.y*ray.x;
                float v=h.x*ray.x+h.y*ray.y;
                float blur=.007f+.56f*rough+.026f*radius;
                float height=.0135f+.126f*radius+1.32f*rough;
                float range=extent*.97f;
                float a=u-range, b=u+range;
                float cover=.5f*(b*rsqrtf(b*b+blur*blur)-a*rsqrtf(a*a+blur*blur));
                float lobe=cover/sq(1.f+sq(v/height));
                glitter=glitter+flux*(fres*lobe*(.014f-.006f*coat)/(.00008f+range*height));
                continue;
            }
            float dx=(halfVector.x-n.x)/across;
            float dy=(halfVector.y-n.y)/along;
            if(projector){
                V h=halfVector-n;
                dx=(h.x*ray.y-h.y*ray.x)/across;
                dy=(h.x*ray.x+h.y*ray.y)/along;
            }
            float lobe=1/sq(1+dx*dx+dy*dy);
            float spec= lobe*fres/(.00008f+across*along*.83f)*(l[7]==1?.028f:.043f);
            glitter=glitter+flux*spec;
        }
        float texture=fmaxf(.09f,.79f+.42f*gravel+.19f*tar-.16f*tracks+.094f*rut+.13f*apron);
        float paintScatter=.66f+.27f*noise(149*x,y*16);
        V diffuse=V{.029f,.029f,.028f}*texture*(1-.51f*wet)+V{.481f,.465f,.407f}*(white*paintScatter);
        float drainage=sat(.94f-.52f*tracks+.14f*rut+.13f*tar);
        float fill=(.115f+.77f*wet+.159f*puddle)*(1-.76f*white)*drainage;
        if(cam[25]<0){
            V schist=V{.036f,.037f,.033f}*(.57f+.15f*tar+.44f*gravel-.24f*wet);
            diffuse=diffuse+schist*sat(1.04f-.44f*white);
            // Polished wheel paths stay dark between the streaks of water.
            diffuse=diffuse*(1.f-.29f*sat(tracks)*sat(1-white));
            lambert=lambert*V{1.027f,1.07f,.981f};
            glitter=glitter*V{1.f,1.042f,.891f};
            float farFilm=sat((distance-8.1f)*.091f);
            fill*=(.59f+.084f*puddle+.112f*gutter+.041f*channel+.55f*sheet);
            glitter=glitter*(1.04f+.23f*puddle+.47f*ridge+.17f*sheet);
            diffuse=diffuse*(.57f-.25f*sheet);
            // The fine texture of submerged aggregate has little effect
            // on a shallow ray compared with the wave slopes above it.
            texture+=sat(puddle+.34f*farFilm)*(.95f-texture)*.61f;
            // The cleared film already enters fill and the microfacet
            // distribution. Keep the same light budget across each rut.
            float grazing=sat((.28f-fall)*6.2f);
            fill+=poolDepth*sat(1.21f-fill)*(.95f-.63f*white);
            fill+=grazing*sat(.17f-head*.19f)*sat(tracks)*(1-.75f*white);
            // A worn marking has a recessed, water-filled centre but a ridge
            // of glass beads at the edges returning the driver's headlights.
            float bead=sat((1.69f-lane)*31.f)*sat(.79f+.38f*tar+.23f*gravel);
            diffuse=diffuse+V{.53f,.47f,.34f}*(white*(.47f+.53f*bead)*sat((31.f-distance)*.082f));
            // Worn beads still return light on the exposed ridges of a stripe.
            diffuse=diffuse+V{.202f,.201f,.19f}*(white*sat(1.21f-.93f*wet));
            float film=sat(1.38f-.92f*tracks)*sat(.22f+head);
            glitter=glitter*(.76f+.46f*farFilm*film);
            // At shallow incidence a ray sees a continuous water film
            // across most of the footprint, including the exposed aggregate.
            float skim=sat((.115f-fall)*15.f)*sat(.86f+.16f*channel-.34f*tracks);
            fill+=skim*sat(.98f-fill)*(.94f-.54f*white);
            // The narrow unresolved crests also scatter light sideways,
            // smoothing contrast where the lamps disappear in the ripples.
            float soft=sat(.56f+.27f*sheet+.23f*trough-.25f*tracks);
            glitter=glitter*(1.f+.82f*skim*soft);
            float wash=(.008f+.087f*skim)*soft*sat(.23f+wet);
            V broad=lambert*V{.42f,.45f,.40f};
            broad=V{broad.x/(1+broad.x),broad.y/(1+broad.y),broad.z/(1+broad.z)};
            mirror=blend(mirror,broad,wash*(1.f-.9f*coat));
            // Shallow, disconnected films between the aggregate ridges
            // collect light from a wider cone than the resolved image.
            // Blend that return into the fraction of the footprint left
            // uncovered by the sharp reflection, preserving its highlights.
            float continuous=sat(.26f+.46f*wet+.24f*sheet-.21f*tracks);
            float scatter=.67f*sat(1.f-fill*.73f)*continuous*(1-.87f*white);
            diffuse=diffuse*(1.f+.51f*scatter);
            mirror=mirror+broad*(scatter*(.066f+.146f*grazing));
            fill+=scatter*sat(1.f-fill)*.62f;
            // The coverage controls the specular return once. Variance
            // across ridges is in the distribution of normals above.
            fill*=(.425f+.25f*water+.26f*coat)*(.56f+.44f*cam[63]);
            glitter=glitter*(.53f+.47f*water)*(.69f+.31f*cam[63]);
            float brokenFilm=sat((.84f-water)*2.34f)*sat((fall-.078f)*15.f);
            diffuse=diffuse*(1.f-.32f*brokenFilm*(1.f-white));
            diffuse=diffuse*(1.f-.28f*water)*(.99f+.35f*chip);
            fill*=1.f-(.41f*cut)*sat(.19f+fall*4.f);
            glitter=glitter*(1.f+.23f*chip-.37f*cut);
            mirror=mirror*V{1.093f,1.149f,1.031f}*(1.f-.05f*farFilm*film)*(1.16f+.076f*sat((distance-5.f)*.12f));
        }
        V baseTerm=diffuse*lambert*(1-.65f*fres);
        V reflectTerm=mirror*(fill*fres);
        V glintTerm=glitter*((.18f+.79f*wet)*(1-.51f*white)*texture*drainage);
        V bounce=V{.019f,.020f,.024f}*(backwash*texture);
        if(cam[25]<0){
            // An exposed rib of thermoplastic has a diffuse shoulder.
            // Keep a weaker specular image in the water on top of it.
            float height=sat((lane-1.654f)*17.f);
            float granules=sat(.64f+.27f*gravel+.36f*coarse-.41f*trough);
            float abrasion=white*height*granules;
            reflectTerm=reflectTerm*(1.f+.28f*abrasion);
            float ridge=sat((1.696f-lane)*34.f);
            baseTerm=baseTerm*(1.f-.14f*abrasion+.19f*white*ridge);
            // Only diffuse fill and the unresolved source lobe are subject
            // to the full soft body shadow. The specular path already
            // intersects the car, including the tyre in front of a lamp.
            // Return from the beaded face of the raised pavement marker.
            float fleck=sat(.37f+.70f*gravel+.41f*tar-.59f*water);
            baseTerm=baseTerm+V{.021f,.022f,.022f}*lambert*(fleck*sat(.85f-.48f*white));
            float beads=white*sat(.56f+.61f*gravel-.25f*trough+.14f*tar);
            baseTerm=baseTerm+returned*(10.5f*beads*(.84f+.19f*ridge));
            float retro=stud*sat((49.f-distance)*.052f)*sat((distance-3.4f)*.29f)*sat((ray.y-.78f)*5.f);
            baseTerm=baseTerm+V{.94f,.87f,.65f}*(retro*sat(.67f+.36f*gravel));
            baseTerm=baseTerm*occlusion;
            // Preserve reflected light in the open gap between the
            // wheels while the road under each tyre receives none.
            V indirect={lambert.x/(1.f+lambert.x),lambert.y/(1.f+lambert.y),lambert.z/(1.f+lambert.z)};
            bounce=blend(bounce,indirect*(.089f*backwash*texture),.76f)*sqrtf(occlusion);
            glintTerm=glintTerm*occlusion;
            // Low ribs of water pushed out beside the rear tread catch
            // the lamps in their broken, exposed slopes. No light reaches
            // the centre of a fresh contact patch.
            float skin=1.f-.89f*sat(filmLoss);
            float shoulder=sat(2.52f*ridge+.23f*wake)*sat(.56f+.51f*channel+.39f*gravel);
            glintTerm=glintTerm*(1.f+1.39f*shoulder);
            baseTerm=baseTerm+indirect*(.063f*shoulder*occlusion);
            // A connected sheet favours the traced image over the broad
            // highlight from unresolved facets and the exposed aggregate.
            float strip=sat(.64f*water+.76f*sheet-.65f*tracks-.48f*ridge);
            reflectTerm=reflectTerm*((.51f+.59f*span+.57f*strip)*(.55f+1.47f*runnel));
            baseTerm=baseTerm*(1.f-.34f*span);
            glintTerm=glintTerm*(1.f-.51f*span);
            reflectTerm=reflectTerm*((.73f+.27f*occlusion)*skin);
            glintTerm=glintTerm*skin;
            occlusion=1.f;
        }
        V value=baseTerm+reflectTerm+glintTerm+bounce;
        // Preview-only probes. Preserve street geometry and the camera response.
        if(cam[16]!=0){
            if(cam[16]==1)value=baseTerm+bounce;
            if(cam[16]==2)value=reflectTerm;
            if(cam[16]==3)value=glintTerm;
            if(cam[16]==4)return V{sat(tracks),wet,sat(poolDepth)}*.32f;
            if(cam[16]==5)return V{sat(wake),sat(ridge),sat(head)}*.32f;
        }
        return value*(occlusion*joint*(1-.45f*seam-.73f*crack));
    }
    D V wheelSpray(V color,V eye,V dir,float limit,const float *obj,float jitter)const{
        // Clip a ray to the rear tyre wake in vehicle space. Integrate
        // extinction along its visible length, including partial segments
        // where the road or another car occludes the spray.
        V o=turn(eye-origin(obj),obj[6],-obj[7]);
        // Water leaves the rotating contact patch at road height. The
        // sprung body's lift changes during braking, the tyre height does not.
        o.z=eye.z;
        const float release=.756f;
        V d=turn(dir,obj[6],-obj[7]);
        if(d.y<.25f)return color;
        float start=fmaxf(0.f,(-5.8f-o.y)/d.y);
        float end=fminf(limit,(release-o.y)/d.y);
        if(start>=end||o.z+d.z*end>1.1f)return color;
        if(fabsf(o.x+.5f*d.x*(start+end))>2.7f+.5f*fabsf(d.x)*(end-start))return color;
        float speed=sat((obj[9]-4.f)*.043f);
        // A spray sheet off the tread and a wider wake of fine droplets
        // scatter light differently. Coarser drops settle more quickly.
        float slip=sat(fabsf(obj[10])*.6f);
        // The impact energy driving atomisation drops rapidly on braking.
        float strength=.19f+.29f*speed+.16f*slip;
        V rear=origin(obj)+V{-.756f*obj[7],.756f*obj[6],0};
        float across=cam[31]-lateral(rear+V{obj[7],-obj[6],0});
        float step=(end-start)/7.f;
        float opacity=0,lit=0,scatter=0,signal=0;
        for(int s=0;s<7;s++){
            V q=o+d*(end-(s+.5f+.49f*jitter)*step);
            float trail=release-q.y;
            // Wet pavement passing the wheel and the slower plume do
            // not have the same velocity. Read the velocity at release
            // from the same axle history that broke the water film.
            float lag=fminf(11.99f,fmaxf(0.f,trail*.72f));
            int idx=(int)lag;
            const float *pair=cam+31+idx*2;
            float travel=2.f/fmaxf(.060f,pair[3]-pair[1]);
            float atom=sat((travel-3.f)*.042f);
            float axis=pair[0]+(pair[2]-pair[0])*(lag-idx);
            float offset=(axis-cam[31])+2.f*lag*across;
            float drift=.36f*cam[30]-trail;
            float wind=noise(q.x*2.2f,drift*1.43f);
            float x=fabsf(q.x-.64f*offset)-.794f-(.047f+.037f*atom)*trail+.079f*wind;
            float height=.012f+(.083f+.085f*atom)*trail-.017f*sq(trail);
            float dx=x/(.105f+.084f*trail);
            float dz=(q.z-height+.086f*wind)/(.064f+.155f*trail);
            if(fabsf(dx)>3.f||fabsf(dz)>3.f)continue;
            float water=sat(.83f+.35f*noise(q.x*1.93f,(cam[30]-trail)*.55f));
            float grain=noise(q.x*19.f+q.z*8.f,drift*3.6f+q.z*9.3f);
            float turbulence=noise(q.x*7.3f+q.z*4.7f,drift*2.2f+q.z*6.1f);
            float body=sat(.68f+.44f*wind+.57f*grain+.35f*turbulence);
            float fine=expf(-1.11f*sq(dx)-.89f*sq(dz)-.45f*trail);
            // Heavier drops leave the tread shoulder at a shallower angle
            // than the mist. Their dispersal begins at the tyre sidewall.
            float edge=(x-.074f-.068f*trail)/(.085f+.055f*trail);
            float sheetZ=.024f+(.066f+.042f*atom)*trail-.025f*sq(trail);
            float fan=expf(-sq(edge)-sq((q.z-sheetZ+.015f*grain)/(.034f+.034f*trail))-.95f*trail);
            // The fine mist is entrained as the car speeds up. Near the
            // contact point the displaced water is still a dense sheet.
            float density=water*body*atom*(fine*(.32f+.26f*atom)+fan*4.24f)*sat(6.34f-trail);
            opacity+=density;
            // The brake and indicator face back. Spray first
            // crosses the lip, then enters the beam behind the corner.
            // Light leaving the lower face of the housing reaches a narrow
            // part of the fan. It is screened behind the bumper.
            float fall=sat(1.3f-.68f*fabsf(q.x));
            float tail=density*expf(-.47f*trail)*sat((trail-.80f)*2.13f)*fall;
            lit+=tail;
            signal+=tail*sat(-q.x*2.f);
            // Forward beams graze the plume outside the tyre shadow.
            scatter+=(density+2.17f*fan*water*body*atom)*sat(.55f-.7f*wind+.33f*grain)*sat((trail-.07f)*1.91f);
        }
        float alpha=1.f-expf(-strength*opacity*step);
        float brake=2*(obj[11]-(int)obj[11]);
        float beam=sat((dir.y-.65f)*3.f)*sat((-dir.z-.032f)*9.f);
        // The bumper and the headlamp cut-off leave a dark region at the
        // foot of each wheel when the following car closes the gap.
        float nearField=sat((-o.y-2.37f)*.23f);
        beam*=nearField;
        V illumination=V{.022f,.026f,.029f}+
            (V{.192f,.221f,.242f}*(beam*scatter)+V{.82f,.041f,.013f}*
                ((.06f+.94f*brake)*lit)+V{.098f,.019f,.001f}*(cam[29]*signal))*(1.f/(.0001f+opacity));
        return blend(color,illumination,alpha*(.63f+.37f*nearField));
    }
    D V taxiSpray(V color,V eye,V dir,float limit,float jitter)const{
        // Both taxi axles stay visible from the side as the driver draws
        // level with the cab. Clip in object space, also for a camera that
        // looks across the road or back at the wheels from the front.
        const float *obj=objects+6*12;
        V o=turn(eye-origin(obj),obj[6],-obj[7]);
        o.z=eye.z;
        float reach=sat((21.f-fabsf(o.y))*.17f);
        if(reach<=0.f)return color;
        V d=turn(dir,obj[6],-obj[7]),rev=invvec(d);
        V p=(V{-2.27f,-1.52f,0}-o)*rev;
        V q=(V{2.27f,3.56f,.68f}-o)*rev;
        float lo=fmaxf(0.f,fmaxf(fminf(p.x,q.x),fminf(p.z,q.z)));
        float hi=fminf(limit,fminf(fmaxf(p.x,q.x),fmaxf(p.z,q.z)));
        if(lo>=hi||fmaxf(p.y,q.y)<=lo||fminf(p.y,q.y)>=hi)return color;
        for(int a=0;a<2;a++){
            float wheel=.78f+a*2.74f;
            float u0=(wheel-2.3f-o.y)*rev.y,u1=(wheel+.04f-o.y)*rev.y;
            float first=fmaxf(lo,fminf(u0,u1));
            float last=fminf(hi,fmaxf(u0,u1));
            if(first>=last)continue;
            float step=(last-first)*.25f,volume=0;
            for(int i=0;i<4;i++){
                V drop=o+d*(first+(i+.5f+.47f*jitter)*step);
                float wake=wheel-drop.y;
                float w=noise(drop.x*6.f+drop.z*11.f,cam[2]*13.f-wake*2.5f);
                float u=(fabsf(drop.x)-.803f-.17f*wake+.04f*w)/(.067f+.165f*wake);
                float v=(drop.z-.044f-.103f*wake+.031f*w)/(.059f+.14f*wake);
                volume+=sat(.65f+w)*expf(-sq(u)-sq(v)-wake)*sat((wake-.085f)*2.7f);
            }
            color=blend(color,V{.051f,.063f,.078f},reach*(1.f-expf(-.89f*volume*step)));
        }
        return color;
    }
    D V spray(V color,V eye,V dir,float t,float jitter)const{
        if(cam[25]<0)color=taxiSpray(color,eye,dir,t,jitter);
        // A short advected wake behind each axle. The cone is truncated by the
        // nearest opaque surface, preventing light leaking through the vehicle.
        if(dir.z>-.014f||dir.y<.4f||t<2.2f)return color;
        for(int j=3;j<(int)cam[18]-1;++j){
            const float *obj=objects+j*12;
            if(obj[11]<0)continue;
            V rear=origin(obj);
            float distance=rear.y-eye.y;
            if(distance<1||distance>45||distance>t*dir.y+5)continue;
            // The cab already has two clipped plumes, including in profile.
            if(cam[25]<0&&j==6)continue;
            if(cam[25]<0&&j==3){
                color=wheelSpray(color,eye,dir,t,obj,jitter);
                continue;
            }
            for(int s=0;s<4;s++){
                float trail=(s+.45f)*1.12f;
                float along=(distance-trail)/dir.y;
                if(along<0||along>t)continue;
                V q=turn(eye+dir*along-rear,obj[6],-obj[7]);
                float drift=cam[2]*23.7f-trail;
                float buffeting=noise(q.x*1.7f,drift*1.45f);
                float fan=.087f+.095f*trail;
                float height=.08f+.103f*trail;
                float dx=(fabsf(q.x)-.795f-.063f*trail+.067f*buffeting)/fan;
                float dz=(q.z-.115f+.057f*buffeting)/height;
                if(fabsf(dx)>3.7f||fabsf(dz)>3)continue;
                float turb=noise(q.x*13+q.z*9,drift*2.35f)+.61f*buffeting;
                float mist=sat((t-along)*1.27f)*expf(-.64f*dx*dx-1.17f*dz*dz)*sat(.098f+.107f*turb)*expf(-trail*.374f);
                V scatter=V{.081f,.102f,.119f}+V{.071f,.012f,.006f}*expf(-trail*.73f)*(1.f+4.f*(obj[11]-(int)obj[11]));
                if(cam[25]<0){
                    float slip=sat((fabsf(obj[10])-1.f)*.67f);
                    float streak=sat(1.f-fabsf(dz)*.74f);
                    mist*=1.f+streak*(.29f+slip*.92f);
                    scatter=scatter+V{.067f,.071f,.068f}*slip;
                }
                color=blend(color,scatter,mist);
            }
        }
        return color;
    }
    D V pane(V rgb,V eye,V dir,Hit h,float rx,float ry)const{
        // Exterior views put a complete vehicle in slot zero instead of
        // the cabin. Its windscreen is already part of the traced mesh.
        if(objects[11]>=0.f)return rgb;
        // The reflected ray through a clear laminated windscreen is clipped
        // to the dashboard assembly. The first surface is inclined by 32 degrees.
        bool interior=(h.inst==0||h.inst==1||(cam[25]<0&&h.inst==(int)cam[18]-2))&&h.t<1.18f;
        if(interior && (cam[25]>=0 || dir.x<.25f))return rgb;
        V normal=unit(V{.047f*dir.x,.847f,.531f+.017f*dir.z});
        float nv=dot(normal,dir);
        float d=(1.342f-dot(normal,eye-V{0,time*cam[26],0}))/fmaxf(.13f,nv);
        if(cam[25]<0 && doorFirst(eye,dir,d)){
            normal=doorNormal();
            nv=dot(normal,dir);
            d=dot(doorPoint()-eye,normal)/nv;
        }else if(interior)return rgb;
        if(d>=h.t||d<=0)return rgb;
        V point=eye+dir*d;
        // Near trim is out of focus in the glass. A curved laminate
        // spreads its reflection in elevation across the defroster slot.
        float blur=cam[25]<0&&normal.x<.8f?.045f:.009f;
        V spread=cam[25]<0?V{rx,ry,ry*.32f}:V{rx,.55f*ry,ry};
        V reflected=unit(refl(dir,normal)+spread*blur);
        Hit mirror=intersect(point,reflected,1.76f,false,true);
        V trim={};
        if(mirror.tri>=0){
            V pos=point+reflected*mirror.t;
            Surface detail=surface(mirror,pos,reflected);
            // Follow the change in light on the pad as the car turns past
            // the shop fronts. Other interior parts use the diffuse fill.
            if(cam[25]<0&&detail.k==5)trim=shadeSimple(detail,pos,reflected,1);
            else trim=detail.e+detail.c*V{.25f,.26f,.275f};
        }
        float response=fresnel(nv,1.52f);
        if(cam[25]<0){
            // The shallow angle along the dashboard increases reflectance.
            // Account for the green cast of the two laminated glass layers.
            // The side glass also catches the neighbouring belt trim.
            // A second internal reflection weakens and shifts bright edges.
            bool side=normal.x>.8f;
            if(side){
                V q=point+V{0,dir.y,dir.z}*.008f;
                Hit alt=intersect(q,reflected,1.74f,false,true);
                if(alt.tri>=0){
                    Surface a=surface(alt,q+reflected*alt.t,reflected);
                    trim=trim*.71f+(a.e+a.c*.28f)*.29f;
                }
                trim=trim*V{2.71f,3.14f,3.18f};
            }else{
                // The top pad has a low-gloss finish. At head-on angles
                // the dark seal produces only a weak second image. Keep
                // the stronger return near the edges of the windscreen.
                float edge=sat((.979f-nv)*5.8f);
                trim=trim*V{.77f,.85f,.74f}*(.56f+.86f*edge);
            }
            // The blue-green shade band is deposited near the header.
            // Express height on the glass so it follows the cabin, not the lens.
            float tint=side?0.f:sat((point.z-1.638f+.036f*sq(point.x))*4.1f);
            rgb=rgb*blend(V{.982f,1.f,.954f},V{.701f,.798f,.789f},tint*tint*(3.f-2.f*tint));
        }
        return rgb*(1-.78f*response)*V{.975f,1.f,.987f}+trim*(response*.87f);
    }
    D V shade(Hit h,V eye,V ray,float rx,float ry)const{
        if(h.tri==-1)return sky(ray);
        V p=eye+ray*h.t;
        if(h.tri==-2)return asphalt(p,ray,h.t,rx,ry);
        Surface s=surface(h,p,ray);
        V org=p+s.n*.0014f;
        float ndv=sat(-dot(s.n,ray));
        if(s.k==17){
            // A thin clear instrument shield. Follow the primary ray through
            // the cover and the reflected ray back into the passenger cabin.
            V start=p+ray*.0008f;
            Hit inner=intersect(start,ray,.38f,false,true);
            V dial={};
            if(inner.tri>=0){
                V q=start+ray*inner.t;
                Surface mark=surface(inner,q,ray);
                dial=shadeSimple(mark,q,ray,1);
            }
            V r=refl(ray,s.n);
            Hit reflected=intersect(org,r,1.38f,false,true);
            V env=sky(r)*.22f;
            if(reflected.tri>=0){
                V pos=org+r*reflected.t;
                Surface trim=surface(reflected,pos,r);
                env=trim.c*.14f+trim.e;
            }else{
                // Grazing slit of light through the rear window. The roof
                // clips lights above it. The lobe tracks each passing lamp.
                for(int i=0;i<(int)cam[19];i++){
                    const float *l=lights+10*i;
                    if(l[7]!=1)continue;
                    V d=lampDelta(l,p);
                    if(d.y>-.5f)continue;
                    float d2=dot(d,d);
                    V delta=unit(d)-r;
                    float width=.024f+.65f*rsqrtf(d2);
                    float g=sq(delta.x/width)+sq(delta.z/(width*.33f));
                    float pass=sat((.47f-r.z)*10);
                    env=env+load(l+3)*(pass*(2.1f*expf(-g)+.083f*expf(-g*.075f))/(d2+1.f));
                }
            }
            float F=fresnel(ndv,1.586f);
            return dial*(1.f-1.55f*F)+env*(1.55f*F);
        }
        V result=shadeSimple(s,p,ray,1);
        if(cam[25]<0&&objects[12*h.inst+11]==-2){
            // Retain the wet sidewall shoulder in silhouette. Light from
            // the road falls off into the contact patch and inside the arch.
            float arc=sat(p.z*13.f)*sat((.39f-p.z)*4.2f);
            float rim=sat(1.1f-ndv);
            // The full response is masked once, after specular evaluation.
            // Retain tread highlights on the exposed shoulder.
            result=result*(.32f+.23f*arc);
            result=result+V{.010f,.012f,.014f}*(arc*(.24f+.76f*rim)*(1.f-s.metal));
        }
        if(h.t>100||(s.k>=20&&s.k!=40))return result;
        bool paint=s.k==3, glass=s.k==4&&objects[12*h.inst+11]>=0;
        bool window=s.k>=10&&s.k<=13&&s.rough<.1f;
        float coat=paint?.067f:glass?.085f:window?.115f:s.k==18?.245f:.036f;
        V base=blend(splat(coat),s.c,s.metal);
        V weight=blend(base,splat(.94f),fifth(1-ndv))*(1-.88f*s.rough);
        if(cam[25]<0&&s.k==18)
            weight=blend(V{.36f,.40f,.42f},splat(.95f),sq(1-ndv))*cam[64];
        // The hand has a broad skin sheen. A sharp secondary ray on a
        // single knuckle can otherwise return a whole headlamp.
        if(s.k!=40&&(s.rough<.41f||paint||glass)){
            V r=refl(ray,s.n);
            float width=paint?.0026f+.20f*sq(fmaxf(0.f,s.rough-.11f)):.25f*sq(s.rough);
            // Only the resolved clear layer sees direct lighting at its hit.
            // Keep broad flake, asphalt, cabin and transmission paths cheap.
            float carMirror=cam[25]<0&&(paint||glass)&&objects[12*h.inst+11]>=0?
                            sat((30.f-h.t)*.125f):0.f;
            if(paint&&cam[25]<0&&h.inst==3&&s.n.z>.53f&&h.t<18.f){
                // Runoff leaves a wider clearcoat lobe on the upward-facing
                // panels. Keep the direct view through the lamp lens sharp.
                const float *obj=objects+12*h.inst;
                V body=rollX(turn(p-origin(obj),obj[6],-obj[7]),-obj[8]);
                float film=sat(.64f+.39f*noise(26.f*body.x,9.f*body.y)
                                   +.23f*noise(63.f*body.x,41.f*body.y));
                // Large droplets on the shallow boot deck distort the reflected
                // shelf light. The vertical body and direct emitters stay sharp.
                float top=sat((s.n.z-.53f)*2.6f)*sat((18.f-h.t)*.125f);
                float run=top*sat((1.24f-body.y)*2.f);
                width+=(.052f*top+.086f*run)*film;
                r=unit(r+s.n*(run*.037f*noise(105.f*body.x,37.f*body.y)));
            }
            V mirror=secondary(org,r,width,rx,ry,carMirror);
            if(cam[25]<0&&s.k==18&&h.t<66.f){
                // The reflection from the second pane of an insulated unit
                // is slightly displaced by differences in glass deflection.
                V inner=unit(s.n+cross3(s.n,V{0,0,1})*.0032f+V{0,0,.0021f});
                V second=secondary(org,refl(ray,inner),.0021f,ry,-rx);
                mirror=blend(mirror,second*V{.87f,.97f,.94f},.26f);
                // Gaskets and metal caps interrupt the return on narrow
                // panes. Tint differences apply to both layers together.
                const float *pane=faces+24*h.tri;
                // Reflection from the outer face extends across the whole
                // module. The tinted backing varies less at grazing angles.
                float across=sat((.66f-ndv)*2.6f);
                float tint=fract2(pane[22],19);
                tint=tint+(1.f-tint)*(.39f*across);
                // Dark backing and metal spandrels alternate behind the
                // outer pane. Lower the diffuse fill, keeping the lamps.
                result=s.e+(result-s.e)*(.087f+.28f*tint);
                mirror=mirror*V{.90f+.12f*tint,.98f+.04f*tint,1.04f-.08f*tint}*(.226f+1.092f*tint);
            }
            if(paint){
                V undercoat=secondary(org,r,.059f,ry,-rx);
                result=result+s.c*undercoat*(.36f+.43f*(1-ndv));
                if(cam[25]<0&&objects[12*h.inst+11]>=0){
                    // A broad coloured flake layer below the sharper dielectric.
                    float grazing=1-ndv;
                    float flake=.018f+.048f*grazing;
                    result=result+undercoat*V{.67f,.82f,1.04f}*(flake*(1-s.rough));
                    mirror=blend(mirror,undercoat,.073f+.45f*s.rough);
                    // Split off the neutral highlight above the tinted base.
                    // The clear layer has a tighter lobe toward grazing angles.
                    weight=blend(V{.049f,.054f,.061f},splat(.87f),fifth(grazing))*
                           (1.f-.67f*s.rough);
                }
                weight=weight+splat(.045f*sat(1.4f-s.rough*4.1f));
                if(cam[25]<0&&objects[12*h.inst+11]>=0)
                    weight=weight+splat(.039f*sat((fabsf(s.n.x)-.58f)*3.5f));
                if(cam[25]<0){
                    // Body-coloured base and reflected highlights stay separate.
                    // A thin dirt film softens the lobe below the belt line.
                    float soil=sat(5.f*(s.rough-.114f));
                    float feather=sat((.65f-p.z)*2.7f)*soil;
                    mirror=blend(mirror,undercoat,.41f*feather);
                    weight=weight*(cam[66]*(1.f-.32f*feather));
                    if(h.inst==0&&objects[11]<0.f){
                        // A thin film over the bonnet broadens the reflected
                        // brake lights without changing the direct view.
                        weight=weight*V{.82f,.90f,.93f};
                        mirror=blend(mirror,undercoat,.17f);
                    }
                    if(h.inst==3){
                        float edge=sat((1.f-ndv)*1.6f);
                        // Reduce diffuse fill on the boot lid, preserving
                        // the side panels at grazing incidence.
                        result=result*(.55f+.33f*edge);
                        // The horizon runs over the curved shoulder as a
                        // thin ribbon, leaving dark paint between highlights.
                        float roll=sat((fabsf(s.n.z)-.23f)*2.4f);
                        weight=weight*(.64f+.69f*edge+.18f*roll);
                    }
                }
            }
            if(cam[25]<0&&window){
                // Occupied rooms sit behind the same glazed facade as
                // empty bays. Reflection strengthens away from the normal.
                weight=blend(V{.187f,.213f,.227f},splat(.86f),sq(1-ndv))*cam[64];
                result=result*(1-.61f*sq(1-ndv));
            }
            if(glass){
                // Follow the view through window surfaces to actual cabin mesh.
                V start=p-s.n*.0025f;
                Hit inner=intersect(start,ray,5.8f);
                V transmission=sky(ray)*.4f;
                if(inner.tri>=0){
                    V behind=start+ray*inner.t;
                    Surface m=surface(inner,behind,ray);
                    if(m.k==4){
                        float through=.5f;
                        // A second windscreen behind the tinted rear pane.
                        // Lights and occupants inside the sedan bypass this loss.
                        if(cam[25]<0)through*=1.f-.952f*sat((s.metal-.025f)*21.f);
                        if(cam[25]<0&&p.z>1.f&&inner.inst==h.inst){
                            // The inner face and opposite pane sit beyond
                            // the heater wires. Tint, obliquity and airborne
                            // moisture cut the contrast of remote lamps.
                            float cosine=sat(-dot(m.n,ray));
                            through*=(h.inst==3?.83f:.72f)*(1.f-fifth(1.f-cosine));
                            V external=secondary(behind+ray*.008f,ray,.007f,rx,ry);
                            float bright=fmaxf(external.x,fmaxf(external.y,external.z));
                            // Through the opposite windscreen a distant tail
                            // lamp loses contrast in both layers of glass.
                            float veil=h.inst==3?1.36f:.42f;
                            transmission=external*(through/(1.f+veil*bright));
                        }else transmission=secondary(behind+ray*.008f,ray,.001f,rx,ry)*through;
                    }
                    else if(cam[25]<0&&inner.inst==h.inst&&behind.z>1.00f&&m.k!=7&&m.k!=8){
                        // A closed cabin is lit mostly from its sides. Separate
                        // soft light through the windows from the low display.
                        const float *car=objects+12*h.inst;
                        V eye=turn(behind-origin(car),car[6],-car[7]);
                        V face=turn(m.n,car[6],-car[7]);
                        float side=face.x*copysignf(1.f,eye.x);
                        float open=sat(.33f+.71f*side+.19f*face.z);
                        float band=sat((1.59f-eye.z)*4.1f)*sat((eye.z-.94f)*6.3f);
                        float dash=sat((eye.y-1.77f)*2.f)*sat(.73f*face.y-.64f*face.z);
                        float back=sat(-face.y+.21f*face.z)*sat(1.94f-eye.y);
                        V fill=V{.107f,.104f,.104f}+V{.24f,.264f,.32f}*(open*band)
                             +V{.048f,.093f,.121f}*dash+V{.114f,.116f,.127f}*back;
                        // Light moves across the seat back under each
                        // street lamp. Project the incoming direction to
                        // the side aperture before integrating its flux.
                        for(int i=0;i<(int)cam[19];++i){
                            const float* l=lights+10*i;
                            if(l[7]!=1&&l[7]!=3)continue;
                            V delta=lampDelta(l,behind);
                            float d2=dot(delta,delta);
                            if(d2>1600.f)continue;
                            V d=turn(delta,car[6],-car[7])*rsqrtf(.01f+d2);
                            float t=fmaxf(0.f,.735f-copysignf(1.f,d.x)*eye.x)/(.01f+fabsf(d.x));
                            float apertureY=eye.y+t*d.y;
                            float top=h.inst==3?1.37f:1.61f;
                            float alpha=sat(.69f+(top-eye.z-t*d.z)*4.1f);
                            float forward=sat((fabsf(apertureY-1.92f)-.16f)*3.f);
                            alpha*=sat((3.02f-apertureY)*4.f)*sat((apertureY-.74f)*4.f);
                            float rim=sat(dot(d,face)*.84f+.16f);
                            float f=alpha*rim*(.25f+.75f*forward);
                            float spill=f*sat((1600.f-d2)*.002f)/(6.f+d2+sq(l[6]));
                            fill=fill+load(l+3)*((h.inst==3?2.63f:.31f)*spill);
                        }
                        if(h.inst==3){
                            // A small amount of light from the high stop
                            // lamp spills under its shroud onto the shelf.
                            float brake=2.f*(car[11]-(int)car[11]);
                            float trap=sat((1.27f-eye.z)*7.f)*sat(2.27f-eye.y);
                            float spill=trap*brake*sat(.53f-.64f*face.y);
                            fill=fill*V{1.74f,1.92f,2.14f}+V{.23f,.009f,.003f}*(spill/(.56f+sq(eye.x*5.f)));
                        }
                        transmission=m.c*fill+m.e;
                    }
                    else transmission=m.c*V{.31f,.34f,.37f}+m.e;
                }
                result=result*.19f+transmission*V{.42f,.52f,.49f}*(.47f+ndv*.53f);
                if(cam[25]<0&&p.z>1.f&&h.t<23.f){
                    // Weak internal return from the far face of the pane.
                    // A compound curve changes its offset across the view.
                    const float* body=objects+12*h.inst;
                    V local=rollX(turn(p-origin(body),body[6],-body[7]),-body[8]);
                    float edge=1.f-ndv;
                    float r0=fresnel(ndv,1.515f);
                    float close=sat((23.f-h.t)*.17f)*sat((p.z-1.f)*25.f);
                    V ghost=unit(r+s.n*(.004f+.012f*edge)+V{0,0,.007f*local.z});
                    V innerReturn=secondary(org,ghost,.0095f,ry,-rx,carMirror);
                    mirror=blend(mirror,innerReturn*V{.78f,.86f,.85f},.31f*close);
                    float pane=fminf(.97f,.015f+1.23f*r0);
                    float runoff=noise(local.x*27.f+local.y*18.f,local.z*5.f);
                    weight=blend(weight,splat(pane*(.98f+.068f*runoff)),close);
                }
                if(cam[25]<0&&h.inst==3){
                    const float* car=objects+12*h.inst;
                    V v=rollX(turn(p-origin(car),car[6],-car[7]),-car[8]);
                    if(v.z>1.012f&&v.y<1.67f&&fabsf(v.x)<.704f){
                        // Conductive traces on the cabin side of the backlight.
                        float strip=wrap((v.z+.021f*sq(v.x)-1.019f)*31.f);
                        float r=fmaxf(.019f,.46f*h.t*31.f/cam[15]);
                        float trace=sat(1.f-fabsf(strip-.5f)/r)*(.016f/r);
                        result=blend(result,V{.068f,.035f,.016f},trace);
                        weight=weight*(1.f-.51f*trace);
                    }
                }
            }
            if(cam[25]<0&&objects[12*h.inst+11]==-2){
                // The rough tyre shoulder loses the narrow specular lobe
                // before the coated alloys or polished rim do.
                weight=weight*(.69f+.31f*s.metal);
            }
            result=result+mirror*weight;
        }
        bool bounce=cam[25]<0&&h.t<68&&s.k!=4&&s.k!=7&&s.k!=8&&
                   (s.k==15||s.k==16||s.k==6||s.k==5||s.k==40||s.k==3||s.k==0);
        if(bounce||h.t<19||((s.k==15||s.k==16)&&h.t<68)){
            V tangent=unit(cross3(s.n,fabsf(s.n.z)<.8f?V{0,0,1}:V{1,0,0}));
            V ao=unit(s.n+tangent*rx+cross3(s.n,tangent)*ry);
            float scale=s.k==15||s.k==16?1.75f:.55f;
            if(bounce){
                float phi=3.14159265f*ry,rad=sqrtf(.5f*(1+rx));
                ao=(tangent*cosf(phi)+cross3(s.n,tangent)*sinf(phi))*rad+
                    s.n*sqrtf(sat(1-rad*rad));
            }
            Hit a=intersect(org,ao,bounce?47.f:scale);
            float occlusion=a.tri==-1?1:.33f+.67f*sat(a.t/scale);
            if(s.k==40)occlusion=a.tri==-1?1.f:.13f+.87f*sat(a.t*18.f);
            if(cam[25]<0&&s.k==18)occlusion=.47f+.53f*occlusion;
            result=s.e+(result-s.e)*occlusion;
            if(bounce&&a.tri>=0){
                // One cosine-weighted sample toward nearby luminous windows
                // and shop interiors. Bound bright emitters handled by area lights.
                Surface b=surface(a,org+ao*a.t,ao);
                V power=b.e+b.c*.064f;
                float peak=fmaxf(power.x,fmaxf(power.y,power.z));
                float gain=.71f*(1.f-.77f*s.metal)*expf(-.015f*a.t);
                // Light admitted through the side window. Count only rays
                // that actually reached an outside surface. Nearby parking
                // lights and shop fronts wash across the upper door as the
                // car passes, leaving the recessed grip and sill in shade.
                if(h.inst==0&&p.x>.33f&&p.y<.84f&&p.z<1.57f&&a.inst>1){
                    float rim=sq(1.f-sat(-dot(s.n,ray)));
                    float fall=sat((p.z-.49f)*2.8f);
                    float fill=(1.28f+2.07f*rim)*fall*sat(ao.x+.15f);
                    gain+=fill*(1-.65f*s.metal);
                    power=power+V{.058f,.067f,.081f}*fall;
                }
                result=result+s.c*power*(gain/(1.f+3.f*peak));
            }
        }
        if(cam[25]<0&&objects[12*h.inst+11]==-2){
            // A tyre is curved into its contact patch. At the bottom it
            // sees very little sky and its own reflection hides the lamp.
            float access=sat((p.z-.005f)*9.8f);
            float tread=sat(1.11f-fabsf(s.n.z));
            result=result*(.019f+.981f*access*access*(3.f-2.f*access))*(1.f-.3f*tread*(1.f-s.metal));
        }
        return result;
    }
};

// One shader and one scene allocation serve both the diagnostic and lit views.
// The clay view freezes the shutter at the centre of the exposure.
D void clay(int x,int y,float *out,const float *nodes,const float *faces,
        const float *materials,const float *objects,const float *atlas,const float *lights,const float *cam){
    int w=cam[0],h=cam[1];
    int j=(int)cam[21];
    float u=rand2(x+933*j,y-j*471),v=rand2(x-j*803,y+4907*j);
    Stage stage{nodes,faces,materials,objects,atlas,lights,cam,0.f};
    V eye=load(cam+3);
    V ray=unit(load(cam+12)*cam[15]+load(cam+6)*(x+.5f+.5f*u-.5f*w)+load(cam+9)*(.5f*h-y-.5f-.5f*v));
    Hit hit=stage.intersect(eye,ray,270.f);
    float shade=.92f;
    if(hit.tri!=-1){
        V p=eye+ray*hit.t;
        V n=hit.tri>=0?stage.normal(hit,ray):V{0,0,1};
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

extern "C" __global__ void metropolis(float *out,const float *nodes,const float *faces,
        const float *materials,const float *objects,const float *atlas,const float *lights,const float *cam){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    int w=cam[0],h=cam[1];
    if(x>=w||y>=h)return;
#if defined(PF_CLAY_ONLY)
    clay(x,y,out,nodes,faces,materials,objects,atlas,lights,cam);
#else
#if !defined(PF_LIT_ONLY)
    if(cam[23]){
        clay(x,y,out,nodes,faces,materials,objects,atlas,lights,cam);
        return;
    }
#endif
    int ix=y*w+x;
    int sample=(int)cam[21];
#if defined(PF_ROAD_PREVIEW) && defined(__HIP_DEVICE_COMPILE__)
    // Optional, preview-only 1-byte-per-pixel mask following the float4 sum.
    // Dispatches for one shutter are ordered on the same stream.
    unsigned char *road=(unsigned char *)(out+4*w*h);
    if(cam[17]==2.f&&!road[ix])return;
#endif
    float rx=rand2(x+sample*5243,y+sample*341),ry=rand2(x-sample*8971,y+sample*1103);
    float sx=wrap(.5f+.75487766f*sample+rx*.46f);
    float sy=wrap(.5f+.56984029f*sample+ry*.46f);
    float row=(y/(float)h-.5f)*(cam[25]<0?.52f:.32f);
    float dt=cam[22]*(wrap(rand2(x,y)*.5f+.5f+sample*.61803399f)-.5f)
             +row*(cam[25]<0?.0075f:cam[22]);
    Stage stage{nodes,faces,materials,objects,atlas,lights,cam,dt};
    V eye=load(cam+3)+V{0,cam[26]*dt,0};
    V ray=unit(load(cam+12)*cam[15]+load(cam+6)*(x+sx-.5f*w)+load(cam+9)*(.5f*h-y-sy));
    if(cam[25]<0){
        // Rotate the complete ray, not just its centre. At the field edge
        // roll and perspective stretch matter during a mirror check.
        V wdt=load(cam+57)*dt;
        V tilt=cross3(wdt,ray);
        ray=unit(ray+tilt+cross3(wdt,tilt)*.5f);
        eye=eye+load(cam+60)*dt;
    }else{
        ray=unit(ray+load(cam+6)*(cam[27]*dt)+load(cam+9)*(cam[28]*dt));
    }
    Hit hit=stage.intersect(eye,ray,270.f);
    // Reflect before the ordinary shading pass. Both branches share the same
    // time, geometry, wet road BRDF, car clearcoat and visible lamp sources.
    V start=eye,incident=ray;
    Hit target=hit;
    bool wing=hit.inst==0&&materials[9*((int)objects[2]+(int)faces[24*hit.tri+18])+8]==38;
    if(wing){
        V n=stage.normal(hit,ray);
        start=eye+ray*hit.t+n*.0006f;
        incident=unit(refl(ray,n)+V{rx,0,ry}*.00046f);
        target=stage.intersect(start,incident,180.f);
    }
#if defined(PF_ROAD_PREVIEW) && defined(__HIP_DEVICE_COMPILE__)
    // Test the target after the mirror ray. A single road sample requires
    // redoing ALL samples at this pixel, in their original addition order.
    if(cam[17]==1.f&&(!sample||target.tri==-2))road[ix]=(target.tri==-2);
#endif
    V radiance=stage.shade(target,start,incident,rx,ry);
    if(wing){
        // Distance to the virtual image, clipped to the focal range of the
        // lens. Apply attenuation before the shared sensor and glare pass.
        radiance=blend(stage.sky(incident),radiance,expf(-.0062f*target.t))*V{.57f,.698f,.747f};
        // Project the etched blind-spot symbol on the curved reflector.
        // The axes correspond to wing() in mirrors.py, in millimetres.
        V relative=start-stage.origin(objects)-V{.817f,.531f,1.018f};
        float u=1000.f*dot(relative,V{.964473f,-.26418f,0})-78.f;
        float v=1000.f*dot(relative,V{.04665f,.170308f,.984286f})-27.f;
        if(fabsf(u)<17.f&&fabsf(v)<13.f){
            // Small car silhouette and two shorter warning waves.
            float sx=fabsf(u-5.2f);
            float sy=v-.46f;
            float body=sat(1.4f*(4.57f-fabsf(sy)))*sat(1.7f*(6.14f-sx-.26f*fmaxf(0.f,sy)));
            float window=sat(1.6f*(1.4f-fabsf(sy-2.f)))*sat(1.5f*(4.36f-.21f*sy-sx));
            float slots=sat(2.31f*(.73f-fabsf(sy+1.26f)))*sat(2.f*(1.38f-fabsf(sx-3.66f)));
            float tyres=sat(2.f*(.92f-fabsf(sy+4.8f)))*sat(1.5f*(1.05f-fabsf(sx-4.26f)));
            float r=sqrtf(sq(u-2.6f)+sq(v+1.f));
            float wave=sat(2.25f*(.96f-fabsf(fabsf(r-11.92f)-1.85f)))*
                       sat((-u-4.21f)*2.f)*sat((.66f*r-fabsf(v+1.f))*1.4f);
            float ink=sat(body*(1.f-window)*(1.f-slots)+tyres+wave);
            // Instance 3 is the overtaking saloon. Switch on as its front
            // enters the area behind the driver's right shoulder.
            V rear=stage.origin(objects+36)-stage.origin(objects);
            float signal=sat((rear.y+10.37f)*1.86f)*sat((1.32f-rear.y)*3.f)*
                         sat((rear.x-1.72f)*2.7f)*sat((5.1f-rear.x)*2.7f);
            float haze=expf(-.0061f*(sq(u-.6f)+1.75f*sq(v)));
            radiance=radiance*(1-.31f*ink)+V{1.65f,.423f,.007f}*((ink+.028f*haze)*signal);
        }
    }else{
        radiance=stage.spray(radiance,eye,ray,hit.t,ry);
    }
    radiance=stage.pane(radiance,eye,ray,hit,rx,ry);
    if(wing)hit.t=1.37f;
    float *p=out+4*ix;
    if(!sample){p[0]=radiance.x;p[1]=radiance.y;p[2]=radiance.z;p[3]=hit.t;}
    else{p[0]+=radiance.x;p[1]+=radiance.y;p[2]+=radiance.z;p[3]+=hit.t;}
#endif
}
