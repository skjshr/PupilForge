// General triangle tracer. The native adapter replaces only the pixel entry.
// World units are metres. RGB, emitted radiance and the accumulation are linear.
#define D __device__ inline
struct V {
    float x,y,z;
    D V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    D V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    D V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    D V operator*(float a)const{return {x*a,y*a,z*a};}
    D V operator/(float a)const{return (*this)*(1.f/a);}
};
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D V cross3(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
D float sq(float a){return a*a;}
D float sat(float a){return fminf(1.f,fmaxf(0.f,a));}
D V unit(V a){return a*rsqrtf(fmaxf(1.e-30f,dot(a,a)));}
D V load(const float *p){return {p[0],p[1],p[2]};}
D V splat(float a){return {a,a,a};}
D V mix3(V a,V b,float f){return a+(b-a)*f;}

namespace pfm {
// PF_MATERIALS
}

D unsigned scramble(unsigned a){
    a^=a>>16; a*=0x7feb352dU; a^=a>>15; a*=0x846ca68bU;
    return a^(a>>16);
}
D float fraction(unsigned h){return float(h>>8)*(1.f/16777216.f);}
// Low-discrepancy sample sequences. Use the same pixel scramble whenever a
// frame is revisited, including after a change to geometry or illumination.
struct Samples {
    unsigned pixel,s;
    D float one(unsigned dimension)const{
        unsigned key=scramble(pixel+dimension*0x9e3779b9U);
        // Distinct strata for the lobe choice and its two coordinates. Shift
        // and reflect a Kronecker lattice per dimension to decorrelate bounces.
        unsigned slot=(dimension+(dimension>>3))&7U;
        unsigned stride=slot<4 ? (slot<2 ? (slot?0xc13fa9a9U:0x91e10da5U)
                                           : (slot==2?0x6a09e667U:0x3c6ef373U))
                               : (slot<6 ? (slot==4?0xbb67ae85U:0x9e3779b9U)
                                          : (slot==6?0x510e527fU:0x437a9767U));
        return fraction(key+((key&1U)?stride:0U-stride)*s);
    }
};
D V tangent(V n){
    return unit(fabsf(n.z)<.96f?V{-n.y,n.x,0.f}:V{n.z,0.f,-n.x});
}
D V disk(V n,float r,float angle){
    V u=tangent(n),v=cross3(n,u);
    float t=6.28318531f*angle;
    return u*(r*cosf(t))+v*(r*sinf(t));
}
D V world(const float *o,V p){
    return {dot(load(o+6),p),dot(load(o+9),p),dot(load(o+12),p)};
}
D V local(const float *o,V p){
    return load(o+6)*p.x+load(o+9)*p.y+load(o+12)*p.z;
}
D V base(const float *o,float dt){return load(o+3)+load(o+15)*dt;}
D float inverse(float x){return fabsf(x)>1.e-19f?1.f/x:copysignf(1.e19f,x);}
D float entry(const float *p,V origin,V inv,float end){
    V a=(load(p)-origin)*inv,b=(load(p+3)-origin)*inv;
    float lo=fmaxf(fminf(a.x,b.x),fmaxf(fminf(a.y,b.y),fminf(a.z,b.z)));
    float hi=fminf(fmaxf(a.x,b.x),fminf(fmaxf(a.y,b.y),fmaxf(a.z,b.z)));
    return hi>=fmaxf(0.f,lo)&&lo<end?lo:1.e30f;
}

// World-space angular velocity left-multiplies the frame pose. The inverse
// rotation removes shutter motion before the ordinary mesh-space transform.
struct Spin {
    V xyz;
    float w;
    bool active;
    D V rotate(V p,float sign=1.f)const{
        if(!active)return p;
        V t=cross3(xyz,p)*2.f;
        return p+t*(w*sign)+cross3(xyz,t);
    }
};
struct Hit {float t,u,v;int object,tri;};
struct World {
    const float *nodes,*faces,*objects,*materials,*lights,*textures,*cam;
    float dt;
    D Spin spin(int j)const{
        if(cam[35]!=1.f||dt==0.f)return {};
        V omega=load(cam+42+3*j);
        float speed2=dot(omega,omega);
        if(speed2<1.e-20f)return {};
        float speed=sqrtf(speed2),halfAngle=.5f*dt*speed;
        return {omega*(sinf(halfAngle)/speed),cosf(halfAngle),true};
    }
    D V sky(V ray)const{
        return mix3(load(cam+24),load(cam+(ray.z>0?27:30)),sqrtf(fabsf(ray.z)));
    }

    // Traverse per-instance trees in local space. The uniform scale changes
    // distances but leaves direction vectors and shading normals unit length.
#if defined(__HIP_DEVICE_COMPILE__)
    __device__ __attribute__((noinline))
#else
    D
#endif
    Hit cast(V eye,V ray,float end,bool shadow)const{
        Hit hit={end,0,0,-1,-1};
        for(int j=0;j<(int)cam[18];j++){
            const float *obj=objects+20*j;
            V delta=eye-base(obj,dt);
            float radius=obj[19];
            if(radius>0.f){
                float d=-dot(delta,ray);
                if(d+radius<0.f||d-radius>=hit.t)continue;
                V lateral=delta+ray*d;
                if(dot(lateral,lateral)>radius*radius)continue;
            }
            Spin pose=spin(j);
            V origin=local(obj,pose.rotate(delta,-1.f))/obj[18];
            V dir=local(obj,pose.rotate(ray,-1.f));
            V inv={inverse(dir.x),inverse(dir.y),inverse(dir.z)};
            const float *tree=nodes+8*(int)obj[0];
            float limit=hit.t/obj[18];
            if(entry(tree+8,origin,inv,limit)>=limit)continue;
            int leaf=(int)tree[0],i=1;
            unsigned pending=0;
            while(true){
                if(i>=leaf){
                    const float *node=tree+8*i;
                    int start=(int)obj[1]+(int)node[6],stop=start+(int)node[7];
                    for(int f=start;f<stop;f++){
                        const float *tri=faces+24*f;
                        V a=load(tri+3),b=load(tri+6),q=cross3(dir,b);
                        float det=dot(a,q);
                        if(fabsf(det)<1.e-15f)continue;
                        V ofs=origin-load(tri);
                        float u=dot(ofs,q)/det;
                        if(u<0.f||u>1.f)continue;
                        V w=cross3(ofs,a);
                        float v=dot(dir,w)/det;
                        if(v<0.f||u+v>1.f)continue;
                        float t=dot(b,w)/det;
                        if(t*obj[18]>1.e-5f&&t<limit){
                            limit=t;
                            hit={t*obj[18],u,v,j,f};
                            if(shadow && materials[16*(int)obj[2]+8]<=0.f)return hit;
                        }
                    }
                }else{
                    int a=2*i;
                    float l=entry(tree+8*a,origin,inv,limit);
                    float r=entry(tree+8*(a+1),origin,inv,limit);
                    if(l<limit||r<limit){
                        pending=(pending<<1)|unsigned(l<limit&&r<limit);
                        i=a+(r<l);
                        continue;
                    }
                }
                // The heap index encodes the path. Carry only one bit per
                // level for unvisited siblings, no private traversal array.
                while(pending){
                    int up=__builtin_ctz(pending);
                    i=(i>>up)^1;
                    pending=(pending>>up)&~1U;
                    if(entry(tree+8*i,origin,inv,limit)<limit)goto resume;
                }
                break;
                resume:;
            }
        }
        return hit;
    }
    D V visibility(V p,V ray,float end)const{
        V light=splat(1.f);
        // Thin straight-through shadow transmittance. Camera paths below
        // refract at each interface instead, including total internal reflection.
        for(int i=0;i<6;i++){
            Hit h=cast(p,ray,end,true);
            if(h.tri<0)return light;
            const float *m=materials+16*(int)objects[20*h.object+2];
            if(m[8]<=0.f)return splat(0.f);
            V tint={sqrtf(m[0]),sqrtf(m[1]),sqrtf(m[2])};
            light=light*tint*(m[8]*.96f);
            float step=h.t+fmaxf(5.e-5f,h.t*3.e-6f);
            end-=step;
            if(end<=0.f)return light;
            p=p+ray*step;
        }
        return splat(0.f);
    }

    D float falloff(float x)const{float s=1.f-sat(x);return sq(sq(s))*s;}
    D float smith(float x,float a2)const{
        return 2.f*x/(x+sqrtf(a2+(1.f-a2)*x*x));
    }

    D V direct(V p,V n,V eye,V color,V f0,float rough,float matte,
               const Samples &rng,unsigned dim)const{
        V out=splat(0.f);
        float nv=fmaxf(.0001f,dot(n,eye));
        for(int j=0;j<(int)cam[19];j++){
            const float *light=lights+8*j;
            V delta=load(light)-p;
            float d2=fmaxf(1.e-9f,dot(delta,delta)),d=sqrtf(d2);
            float radius=light[3];
            V axis=delta/d;
            float angular=sq(radius)/(d2+sq(radius));
            float nl=dot(n,axis);
            if(nl<=-sqrtf(angular))continue;
            float radial=sqrtf(angular*rng.one(dim+2*j));
            float c=sqrtf(1.f-radial*radial);
            V sample=axis*c+disk(axis,radial,rng.one(dim+2*j+1));
            V shadow=visibility(p,sample,fmaxf(.00001f,d*c-radius*.5f-.00008f));
            if(dot(shadow,shadow)<1.e-10f)continue;
            // Broaden the GGX lobe by the solid angle of the source. This
            // approximates an area integral without a rare bright delta spike.
            float a2=fminf(1.f,sq(sq(rough))+.24f*angular);
            V halfv=unit(axis+eye);
            float nh=sat(dot(n,halfv)),vh=sat(dot(halfv,eye));
            V f=mix3(f0,splat(1.f),falloff(vh));
            float distribution=a2/(3.14159265f*sq((1.f-nh*nh)+a2*nh*nh));
            float diffuse=fmaxf(0.f,angular<.001f?nl:dot(n,sample));
            float visibilityTerm=smith(nv,a2)*smith(sat(nl),a2)/(4.f*nv);
            V brdf=color*(splat(1.f)-f)*(matte*.318309886f*diffuse)
                   +f*(distribution*visibilityTerm);
            float fog=cam[33]>0.f?expf(-cam[33]*d):1.f;
            out=out+load(light+4)*shadow*brdf*(fog/(d2+sq(radius)));
        }
        return out;
    }

    // At the first clear interface trace both Fresnel lobes. A rare reflected
    // highlight otherwise has only a few percent chance of surviving a preview.
    // Store one extra ray, never an exponentially growing stack of branches.
    struct Path {V eye,ray,weight;bool rough;};
    D V radiance(V eye,V ray,const Samples &rng,float &distance)const{
        Path current={eye,ray,splat(1.f),false};
        V sum=splat(0.f);
        for(int start=0;start<2;start++){
            Path extra={};
            sum=sum+walk(current,rng,distance,start,extra);
            if(dot(extra.weight,extra.weight)<1.e-7f)break;
            current=extra;
        }
        return sum;
    }
    D V walk(Path path,const Samples &rng,float &distance,int start,Path &extra)const{
        V eye=path.eye,ray=path.ray,weight=path.weight,result=splat(0.f);
        int mode=(int)cam[34];
        float travel=start?distance:0.f;
        bool roughPath=path.rough;
        for(int depth=start;depth<=(int)cam[20];depth++){
            Hit hit=cast(eye,ray,1.e18f,false);
            if(hit.tri<0){
                if(mode)return mode==1?splat(.04f):splat(0.f);
                return result+weight*sky(ray);
            }
            if(depth==0)distance=hit.t;
            travel+=hit.t;
            const float *o=objects+20*hit.object,*tri=faces+24*hit.tri;
            const float *m=materials+16*(int)o[2];
            V p=eye+ray*hit.t;
            V q=load(tri)+load(tri+3)*hit.u+load(tri+6)*hit.v;
            V geometric=unit(world(o,cross3(load(tri+3),load(tri+6))));
            Spin pose=spin(hit.object);
            V incident=pose.rotate(ray,-1.f);
            bool entering=dot(geometric,incident)<0.f;
            if(!entering)geometric=geometric*(-1.f);
            V ns=load(tri+9)*(1-hit.u-hit.v)+load(tri+12)*hit.u+load(tri+15)*hit.v;
            if(dot(ns,ns)<1.e-8f)ns=local(o,geometric);
            ns=unit(ns);
            if(dot(world(o,ns),incident)>0.f)ns=ns*(-1.f);
            geometric=pose.rotate(geometric);

            if(mode==3)return splat(cam[17]/(cam[17]+distance));
            if(mode==5){
                // One sample per pixel gives an exact primary hit ID in the fourth channel.
                distance=float(hit.object+1);
                unsigned id=scramble((unsigned)hit.object+1);
                return V{float(id&255U),float((id>>8)&255U),float((id>>16)&255U)}/255.f;
            }
            if(mode==1){
                V n=pose.rotate(world(o,ns));
                return splat(.08f+.59f*sat(dot(n,unit(V{-.45f,-.32f,.82f})))+
                             .22f*sat(-dot(n,ray)));
            }
            V color=load(m);
            float rough=m[3];
            pfm::texture(m,textures,q,ns,color,rough,travel/(cam[15]*o[18]),tri,hit.u,hit.v);
            rough=fmaxf(.044f,sat(rough));
            V n=unit(pose.rotate(world(o,ns)));
            if(dot(n,geometric)<=0.f||dot(n,ray)>=-.00001f)n=geometric;
            if(mode==2)return n*.5f+splat(.5f);
            if(mode==4)return color;

            // Along each segment use homogeneous extinction and a horizon
            // source term. No screen-space compositing or scene-specific cues.
            if(cam[33]>0.f){
                float t=expf(-cam[33]*hit.t);
                result=result+weight*load(cam+24)*(1.f-t);
                weight=weight*t;
            }
            float metal=m[7],transmit=m[8],ior=m[9];
            float f=sq((ior-1.f)/(ior+1.f));
            V specular=mix3(splat(f),color,metal);
            float eps=fmaxf(.000045f,1.5e-6f*fmaxf(hit.t,
                fmaxf(fabsf(p.x),fmaxf(fabsf(p.y),fabsf(p.z)))));
            V offset=geometric*eps;
            unsigned dim=16U+unsigned(depth)*128U;
            V incoming=load(m+4)+direct(p+offset,n,ray*(-1.f),color,specular,rough,
                                      (1.f-metal)*(1.f-transmit),rng,dim+7U);
            // Small emitters or glints seen through a diffuse bounce can
            // dominate a low-sample estimate. Soft-limit only indirect energy
            // after a rough scattering event. Raise the knee as samples grow.
            V contribution=weight*incoming;
            if(roughPath){
                float peak=fmaxf(contribution.x,fmaxf(contribution.y,contribution.z));
                float knee=(.068f+.58f*fmaxf(result.x,fmaxf(result.y,result.z)))*
                           sqrtf(fmaxf(1.f,cam[23]*.061f));
                if(peak>knee)
                    contribution=contribution*((2.f-knee/peak)*knee/peak);
            }
            result=result+contribution;
            if(depth==(int)cam[20])break;

            // Sample a scattering lobe. The dielectric Fresnel probability
            // cancels its own weight. Conductors tint the reflected path.
            float nv=sat(-dot(ray,n));
            float fresnel=f+(1.f-f)*falloff(nv);
            float specChance=metal+(1.f-metal)*fresnel;
            float choice=rng.one(dim);
            float u=rng.one(dim+1),v=rng.one(dim+2);
            eye=p+offset;
            // On polished opaque surfaces, integrate the diffuse remainder
            // separately from the specular lobe, also at the first hit only.
            if(depth==0&&transmit==0.f&&rough<.27f&&specChance>.001f&&specChance<1.f){
                V diffuse=n*sqrtf(1.f-u)+disk(n,sqrtf(u),v);
                extra={eye,dot(diffuse,geometric)>0.f?unit(diffuse):geometric,
                       weight*color*(1.f-specChance),true};
                choice=0.f;
                weight=weight*specChance;
            }
            float nonDiffuse=specChance+(1.f-specChance)*transmit;
            if(choice<nonDiffuse){
                float alpha=rough*rough;
                float cosine=sqrtf((1.f-u)/(1.f-u+alpha*alpha*u));
                V halfv=n*cosine+disk(n,sqrtf(sat(1.f-cosine*cosine)),v);
                if(dot(halfv,ray)>=0.f)halfv=n;
                float vh=sat(-dot(ray,halfv));
                float eta=entering?1.f/ior:ior;
                float k=1.f-eta*eta*(1.f-vh*vh);
                // Conditional on sampling a non-diffuse event, the reflection
                // fraction is F / (F + (1-F)*transmission). Both rays have
                // the same sampled microfacet. Leave TIR as a single path.
                if(depth==0&&transmit>.5f&&k>0.f&&specChance<1.f){
                    V reflected=unit(ray+halfv*(2.f*vh));
                    if(dot(reflected,geometric)>0.f){
                        float g=smith(sat(dot(n,reflected)),alpha*alpha);
                        V tint=mix3(specular,splat(1.f),falloff(nv));
                        extra={eye,reflected,weight*tint*(g/nonDiffuse),rough>.28f};
                        weight=weight*(1.f-specChance/nonDiffuse);
                        choice=1.f;
                    }
                }
                if(choice>=specChance && k>0.f){
                    V refracted=ray*eta+halfv*(eta*vh-sqrtf(k));
                    if(dot(refracted,geometric)<0.f){
                        eye=p-offset;
                        ray=unit(refracted);
                        if(entering)weight=weight*color;
                    }else{
                        ray=unit(ray-geometric*(2.f*dot(ray,geometric)));
                    }
                }else{
                    roughPath=roughPath||rough>.28f||(metal<.5f&&transmit<.2f);
                    V reflected=ray+halfv*(2.f*vh);
                    if(dot(reflected,geometric)<=0.f)
                        reflected=ray-geometric*(2.f*dot(ray,geometric));
                    ray=unit(reflected);
                    if(choice<specChance){
                        V tint=mix3(specular,splat(1.f),falloff(nv));
                        weight=weight*tint*(smith(sat(dot(n,ray)),alpha*alpha)/specChance);
                    }
                }
            }else{
                roughPath=true;
                V diffuse=n*sqrtf(1.f-u)+disk(n,sqrtf(u),v);
                ray=dot(diffuse,geometric)>0.f?unit(diffuse):geometric;
                weight=weight*color;
            }
            if(dot(weight,weight)<1.e-7f)break;
        }
        return result;
    }
};

extern "C" __global__ void trace(float *out,const float *nodes,const float *faces,
        const float *objects,const float *materials,const float *lights,
        const float *textures,const float *cam){
    int x=blockIdx.x*blockDim.x+threadIdx.x;
    int y=blockIdx.y*blockDim.y+threadIdx.y;
    int w=(int)cam[0],h=(int)cam[1];
    if(x>=w||y>=h)return;
    int index=y*w+x;
    unsigned s=(unsigned)cam[21];
    Samples rng={scramble((unsigned)index),s};
    float dt=0.f,jx=.5f,jy=.5f;
    if(cam[23]>1.f){
        dt=cam[22]*(rng.one(2)-.5f);
        jx=rng.one(0);
        jy=rng.one(1);
    }
    V eye=load(cam+3)+load(cam+36)*dt;
    V right=load(cam+6),up=load(cam+9),forward=load(cam+12);
    V direction=forward+(right*(x+jx-.5f*w)+up*(.5f*h-y-jy))/cam[15];
    if(cam[16]>0.f&&cam[34]==0.f){
        float angle=6.28318531f*rng.one(5);
        V lens=(right*cosf(angle)+up*sinf(angle))*(cam[16]*sqrtf(rng.one(4)));
        eye=eye+lens;
        direction=direction-lens/fmaxf(.00001f,cam[17]);
    }
    direction=unit(direction+cross3(load(cam+39),direction)*dt);
    World scene={nodes,faces,objects,materials,lights,textures,cam,dt};
    float distance=0.f;
    V rgb=scene.radiance(eye,direction,rng,distance);
    float *pixel=out+4*index;
    if(s){
        rgb=rgb+load(pixel);
        distance+=pixel[3];
    }
    pixel[0]=rgb.x;pixel[1]=rgb.y;pixel[2]=rgb.z;pixel[3]=distance;
}
