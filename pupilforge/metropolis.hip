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
D V rollX(V a,float angle){
    float c=cosf(angle),s=sinf(angle);
    return {a.x,c*a.y-s*a.z,s*a.y+c*a.z};
}
D V bladeAxes(V p,float angle,bool world){
    const V a={-1,0,0},b={0,-.531f,.847f},n={0,.847f,.531f};
    V x=a*cosf(angle)+b*sinf(angle),y=b*cosf(angle)-a*sinf(angle);
    return world?x*p.x+y*p.y+n*p.z:V{dot(p,x),dot(p,y),dot(p,n)};
}
D float nearBox(const float *p,V origin,V rev,float far){
    V a=(load(p)-origin)*rev,b=(load(p+3)-origin)*rev;
    float lo=fmaxf(fmaxf(fminf(a.x,b.x),fminf(a.y,b.y)),fminf(a.z,b.z));
    float hi=fminf(fminf(fmaxf(a.x,b.x),fmaxf(a.y,b.y)),fmaxf(a.z,b.z));
    return hi>=fmaxf(.00028f,lo)&&lo<far ? lo : 1.e8f;
}
struct Hit {float t,u,v; int tri,inst;};
struct Surface {V c,e,n;float rough,metal;int k;};
struct Stage {
    const float *nodes,*faces,*materials,*objects,*atlas,*lights,*cam;
    float time;
    D V origin(const float *obj)const{
        return load(obj+3)+V{0,obj[9]*time,0};
    }
    D Hit intersect(V org,V dir,float far,bool any=false)const{
        Hit h={far,0,0,-1,-1};
        if(dir.z<-.00001f && org.z>0){
            float d=-org.z/dir.z;
            if(d<h.t && fabsf(org.x+d*dir.x)<5.72f){
                h.t=d;h.tri=-2;
            }
        }
        for(int j=0;j<(int)cam[18];++j){
            const float *obj=objects+12*j;
            V o=org-origin(obj),r=dir;
            if(obj[11]==-3){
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
            }
            V rev=invvec(r);
            const float *tree=nodes+8*(int)obj[0];
            if(nearBox(tree+8,o,rev,h.t)>=h.t)continue;
            int idx=1,stack[30],sp=0;
            while(true){
                const float *p=tree+8*idx;
                if(p[7]){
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
                    if(fminf(l,b)<h.t){
                        idx=a+(l>b);
                        if(fmaxf(l,b)<h.t)stack[sp++]=a+(l<=b);
                        continue;
                    }
                }
                do{
                    if(!sp)break;
                    idx=stack[--sp];
                    if(nearBox(tree+8*idx,o,rev,h.t)<h.t)goto visit;
                }while(sp);
                break;
                visit:;
            }
        }
        return h;
    }
    D V sky(V dir)const{
        float band=expf(-fabsf(dir.z)*3);
        return V{.0038f,.0051f,.0081f}+V{.020f,.018f,.016f}*band+V{.0028f,.0020f,.0016f}*noise(dir.x*6,dir.z*8);
    }
    D Surface surface(const Hit &hit,V p,V r)const{
        const float *f=faces+24*hit.tri,*obj=objects+12*hit.inst;
        const float *m=materials+9*((int)obj[2]+(int)f[18]);
        V n=load(f+9)*(1-hit.u-hit.v)+load(f+12)*hit.u+load(f+15)*hit.v;
        if(dot(n,n)<1.e-6f)n=cross3(load(f+3),load(f+6));
        n=unit(obj[11]==-3?bladeAxes(n,obj[6]+obj[7]*time,true):obj[11]==-2?turn(rollX(n,obj[6]+obj[7]*time),cosf(obj[8]),sinf(obj[8])):turn(n,obj[6],obj[7]));
        if(dot(n,r)>0)n=n*(-1);
        V c=load(m),e=load(m+4);
        float rough=m[3],metal=m[7];
        int k=m[8];
        if(k==3&&obj[11]>0){
            if(obj[11]==1)c=V{.53f,.52f,.45f};
            if(obj[11]==2)c=V{.033f,.039f,.042f};
        }
        if(k==4&&obj[11]>=0){
            V local=p-origin(obj);
            // Smoked rear glass, fine heater conductors and a curved frame.
            float heater=expf(-sq((wrap(local.z*29.f)-.5f)*12));
            n=unit(n+V{local.x*.16f,0,.07f*local.x*local.x});
            e=e+V{.016f,.009f,.004f}*heater;
        }
        if(k==3){
            V local=p-origin(obj);
            float grain=noise(local.x*266,local.y*63+local.z*209);
            c=c*(1+.09f*grain);
            n=unit(n+V{.035f*local.x,.007f,grain*.009f});
        }
        if(k==7 || k==8){
            float brake=hit.inst==2?cam[23]:0;
            e=e*(k==7?(.78f+2.64f*brake):(.001f+brake));
        }
        if(k==5||k==6){
            V local=p-origin(obj);
            float u=local.x+local.y*.74f,v=local.z+local.y*.29f;
            if(k==5){
                float s=noise(u*750,v*750);
                c=c*(.94f+.24f*s);
                n=unit(n+V{s,noise(u*550+21,v*500),0}*.047f);
            }else{
                float drip=noise(p.y*22,p.z*1.8f),aggregate=noise(p.y*260,p.z*180);
                float patch=noise(p.y*1.4f,p.z*.92f);
                c=c*(.87f+.24f*patch+.14f*aggregate+.12f*drip)*(.51f+.49f*sat(p.z*3));
                n=unit(n+V{0,aggregate,drip}*.044f);
            }
        }
        if(f[19]){
            float u=f[19]==1?hit.u+hit.v:hit.u;
            float v=f[19]==1?hit.v:hit.u+hit.v;
            if(k>=20&&k<=33){
                float a=atlas[(k-20)*512*512+(int)(sat(v)*511)*512+(int)(sat(u)*511)];
                float boxLight=.96f+.04f*cosf(u*25)+.02f*noise(v*3,u*18);
                e=blend(c,e,a)*(boxLight*(k>=32?.56f:1.f));
                c=splat(.06f);rough=.3f;
            }
            if(k>=10&&k<=13){
                float sy=v*fmaxf(1,roundf(f[21]/3.3f)), sx=u*fmaxf(1,roundf(f[20]/1.55f));
                int i=(int)sx,j=(int)sy,seed=(int)f[22];
                float x=wrap(sx),y=wrap(sy);
                float dx=fminf(x,1-x);
                float group=fract2(i/3+seed,j);
                float room=fract2(i+seed,j+135);
                float floor=fract2(j,seed);
                float m0=k==12?.22f:(k==10?.13f:.074f);
                float m1=k==11?.85f:k==13?.64f:.73f;
                float inner=dx>.032f&&y>m0&&y<m1;
                bool on=group*.55f+floor*.45f>(k==10?.35f:k==12?.58f:.49f);
                bool blind=room<.22f;
                float ceiling=sat((m0+.16f-y)*7);
                float furniture=(y>m1-.14f*fract2((int)(sx*6)+seed,j))?.18f:1;
                float lum=inner?(on?(.26f+floor*floor+.65f*room):.009f):0;
                if(blind)lum*=.13f+.06f*cosf(y*76.f);
                if(room>.5f && x>.83f)lum*=.44f;
                lum*=furniture*(.76f+ceiling*1.4f);
                if(y>m0+.026f && y<m0+.072f && x>.15f&&x<.82f&&on&&room>.27f)lum*=2.5f;
                if(k==13&&fabsf(x-.49f)<.022f)lum*=.07f;
                lum*=room<.12f?.06f:1.f;
                if(x>.62f&&y>.54f&&room>.57f)lum*=.16f;
                float mullion=sat(fabsf(dx-.27f)*75);
                lum*=room>.77f?.32f+.68f*mullion:1.f;
                e=e*blend(V{1.15f,.89f,.73f},V{.69f,.91f,1.14f},group)*lum;
                c=c*(inner?.46f:.94f);
                rough=inner?.08f:.43f;
            }
        }
        return {c,e,n,rough,metal,k};
    }
    D V shadeSimple(const Surface &s,V p,V ray,float occ)const{
        V skyTint=blend(V{.019f,.021f,.026f},V{.082f,.096f,.122f},sat(.45f+.55f*s.n.z));
        V light=skyTint, spec={};
        bool cabin=s.k==5||p.y-cam[20]<1.2f;
        if(p.z<11&&fabsf(p.x)<13){
            for(int i=0;i<(int)cam[19];i++){
                const float *l=lights+8*i;
                V delta=load(l)-p;
                float d2=dot(delta,delta);
                if(d2>1000)continue;
                V dir=delta*rsqrtf(.00001f+d2);
                float angle=sat(dot(dir,s.n));
                if(angle<=0)continue;
                float beam=l[7]==1?sat(dir.z*1.25f):l[7]==2?sat((-dir.y-.72f)*5)*sat((dir.z+.014f)*19+.28f):sat(dir.y*1.8f);
                if(l[7]==0&&d2<1.8f)beam*=.015f;
                if(l[7]==2&&d2<115.f&&beam>.04f){
                    Hit caster=intersect(p+s.n*.0012f,dir,sqrtf(d2)-.15f,true);
                    if(caster.tri>=0)beam*=.03f;
                }
                V power=load(l+3)*(beam/(d2+l[6]*l[6]));
                light=light+power*angle;
                V halfway=unit(dir-ray);
                float cs=sat(dot(halfway,s.n)),a2=fmaxf(.002f,sq(sq(s.rough))+.27f*sq(l[6])/(1+d2));
                float ndf=a2/fmaxf(.000005f,sq(1+cs*cs*(a2-1)));
                spec=spec+power*(ndf*.0055f*angle);
            }
        }
        if(cabin){
            light=light*.15f+V{.007f,.011f,.02f};
            spec=spec*.06f;
        }
        return s.e+(s.c*light*(1-.74f*s.metal)+spec*(.4f+s.metal))*occ;
    }
    D V secondary(V p,V dir,float rough,float rx,float ry)const{
        V tangent=unit(cross3(dir,fabsf(dir.z)<.9f?V{0,0,1}:V{1,0,0}));
        dir=unit(dir+(tangent*rx+cross3(dir,tangent)*ry)*rough);
        Hit b=intersect(p,dir,220.f);
        V skyColor=sky(dir);
        if(b.tri==-1)return skyColor;
        if(b.tri==-2)return {.018f,.022f,.028f};
        V pos=p+dir*b.t;
        Surface other=surface(b,pos,dir);
        V distant=other.e+other.c*V{.12f,.13f,.145f};
        return blend(skyColor,distant,expf(-.006f*b.t));
    }
    D V asphalt(V p,V ray,float distance,float rx,float ry)const{
        float x=p.x,y=p.y;
        float gravel=noise(x*133,y*127)+.5f*noise(x*262,y*187);
        float tar=noise(x*7.2f,y*3.3f)+.5f*noise(x*31.f,y*15.f);
        float coarse=noise(x*1.28f,y*.62f)+.34f*noise(x*5.6f,y*2.6f);
        float lane=fabsf(x-3.45f*roundf(x/3.45f));
        float tracks=expf(-sq((lane-.786f)*4.6f));
        float wet=sat(.56f-.22f*tracks+.34f*coarse+.09f*tar);
        float broken=wrap((y+2)/10)<.415f?1.f:0.f;
        float white=(lane>1.65f+.008f*gravel&&fabsf(x)<4.9f)?broken:0;
        if(fabsf(fabsf(x)-5.035f)<.094f)white=1;
        white*=sat(.92f+.25f*gravel+.18f*tar+.2f*coarse);
        float seam=sat(1-fabsf(x-1.51f-.04f*coarse)*72);
        float crack=sat(1-fabsf(x+1.23f+.11f*noise(y*4,x*.3f)+.17f*coarse)*103);
        float joint=fabsf(wrap(y/22)-.64f)<.0024f?.54f:1.f;
        float rough=(.008f+.036f*(1-wet))*cam[24];
        float a=noise(x*13,y*6)+gravel*.22f,b=noise(x*29,y*16)+.28f*gravel;
        V n=unit({(a+.64f*rx)*rough,(b+.70f*ry)*rough*.69f,1});
        V reflected=refl(ray,n);
        reflected.z=fabsf(reflected.z);
        V mirror=secondary(p+V{0,0,.001f},reflected,.002f,rx,ry);
        mirror=V{fminf(2.8f,mirror.x),fminf(2.7f,mirror.y),fminf(2.67f,mirror.z)};
        float fall=sat(-ray.z),fres=.026f+.974f*fifth(1-fall);
        float occlusion=1,backwash=0;
        for(int j=0;j<(int)cam[18];j++){
            const float *obj=objects+j*12;
            if(obj[11]<0)continue;
            V offset=p-origin(obj);
            float ax=fmaxf(fabsf(offset.x)-.76f,0.f);
            float ay=fmaxf(fabsf(offset.y-2.3f)-1.87f,0.f);
            occlusion*=1-.72f*expf(-ax*ax*9-ay*ay*4.6f);
            // Wet asphalt under the lip picks up diffuse light spilling through
            // the gap. Keep the wheel contact patches occluded separately.
            backwash+=expf(-sq(offset.y-.31f)*1.6f-sq(offset.x*1.05f));
            float ty=fminf(fabsf(offset.y-.85f),fabsf(offset.y-3.7f));
            occlusion*=1-.99f*expf(-sq((fabsf(offset.x)-.795f)*5.2f)-sq(ty*2.85f));
        }
        V lambert={.12f,.14f,.17f},glitter={};
        for(int i=0;i<(int)cam[19];i++){
            const float *l=lights+8*i;
            V delta=load(l)-p;
            float d2=dot(delta,delta);
            if(d2>2000.f)continue;
            V L=delta*rsqrtf(.00001f+d2);
            float beam=l[7]==1?sat(L.z*1.22f):l[7]==2?sat((-L.y-.67f)*4)*sat((.67f-L.z)*2.4f)*.43f:sat(L.y*3);
            V flux=load(l+3)*(beam/(d2+sq(l[6])));
            lambert=lambert+flux*L.z;
            if(l[7]==2||delta.y<=0)continue;
            float width=l[7]==1?.025f:.062f;
            float sx=(L.x-ray.x+rough*(.42f*a+.27f*rx))/(width+.15f*rough);
            float sy=(L.z-fall+rough*b)/(.195f+.74f*rough);
            float weight=expf(-.5f*(sx*sx+sy*sy));
            glitter=glitter+flux*(weight*(l[7]==1?1.24f:1.23f));
        }
        float texture=fmaxf(.12f,.97f+.33f*gravel+.19f*tar-.32f*tracks);
        V diffuse=V{.019f,.021f,.023f}*texture+V{.45f,.44f,.39f}*white;
        V value=diffuse*lambert+mirror*((.44f+.57f*wet)*fres*(1-.63f*white))
                +glitter*((.31f+.52f*wet)*(1-.39f*white)*texture);
        value=value+V{.038f,.037f,.043f}*(backwash*texture);
        return value*(occlusion*joint*(1-.45f*seam-.73f*crack));
    }
    D V spray(V color,V eye,V dir,float t)const{
        // A short advected wake behind each axle. The cone is truncated by the
        // nearest opaque surface, preventing light leaking through the vehicle.
        if(dir.z>-.014f||dir.y<.4f||t<2.2f)return color;
        for(int j=2;j<(int)cam[18]-1;++j){
            const float *obj=objects+j*12;
            if(obj[11]<0)continue;
            V rear=origin(obj);
            float distance=rear.y-eye.y;
            if(distance<1||distance>45||distance>t*dir.y+5)continue;
            for(int s=0;s<4;s++){
                float trail=(s+.45f)*1.12f;
                float along=(distance-trail)/dir.y;
                if(along<0||along>t)continue;
                V q=eye+dir*along-rear;
                float fan=.116f+.081f*trail;
                float height=.13f+.14f*trail;
                float dx=(fabsf(q.x)-.79f-.05f*trail)/fan;
                float dz=(q.z-.117f)/height;
                if(fabsf(dx)>3.7f||fabsf(dz)>3)continue;
                float turb=noise(q.x*12+q.z*9,trail*6+cam[2]*26);
                float mist=expf(-.64f*dx*dx-1.17f*dz*dz)*(.147f+.103f*turb)*expf(-trail*.41f);
                V scatter=V{.106f,.126f,.148f}+V{.161f,.014f,.005f}*expf(-trail*.73f)*(j==2?1+cam[23]*2:1.f);
                color=blend(color,scatter,mist);
            }
        }
        return color;
    }
    D V shade(Hit h,V eye,V ray,float rx,float ry)const{
        if(h.tri==-1)return sky(ray);
        V p=eye+ray*h.t;
        if(h.tri==-2)return asphalt(p,ray,h.t,rx,ry);
        Surface s=surface(h,p,ray);
        V org=p+s.n*.0014f;
        float ndv=sat(-dot(s.n,ray));
        V result=shadeSimple(s,p,ray,1);
        if(h.t>100||s.k>=20)return result;
        float gloss=s.k==3?.14f:s.k==4?.215f:.038f;
        V base=blend(splat(gloss),s.c,s.metal);
        V weight=blend(base,splat(.94f),fifth(1-ndv))*(1-.88f*s.rough);
        if(s.rough<.41f||s.k==3||s.k==4){
            V r=refl(ray,s.n);
            float width=s.k==3?.011f:.26f*sq(s.rough);
            V mirror=secondary(org,r,width,rx,ry);
            result=result+mirror*weight;
        }
        if(h.t<19){
            V tangent=unit(cross3(s.n,fabsf(s.n.z)<.8f?V{0,0,1}:V{1,0,0}));
            V ao=unit(s.n+tangent*rx+cross3(s.n,tangent)*ry);
            Hit a=intersect(org,ao,.55f);
            float occlusion=a.tri==-1?1:.43f+.57f*sat(a.t/.55f);
            result=s.e+(result-s.e)*occlusion;
        }
        return result;
    }
};

extern "C" __global__ void metropolis(float *out,const float *nodes,const float *faces,
        const float *materials,const float *objects,const float *atlas,const float *lights,const float *cam){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    int w=cam[0],h=cam[1];
    if(x>=w||y>=h)return;
    int ix=y*w+x;
    int sample=(int)cam[21];
    float rx=rand2(x+sample*5243,y+sample*341),ry=rand2(x-sample*8971,y+sample*1103);
    float sx=wrap(.5f+.75487766f*sample+rx*.46f);
    float sy=wrap(.5f+.56984029f*sample+ry*.46f);
    float dt=cam[22]*(wrap(rand2(x,y)*.5f+.5f+sample*.61803399f)-.5f+(y/(float)h-.5f)*.32f);
    Stage stage{nodes,faces,materials,objects,atlas,lights,cam,dt};
    V eye=load(cam+3)+V{0,cam[20]+25*dt,0};
    V ray=unit(load(cam+12)*cam[15]+load(cam+6)*(x+sx-.5f*w)+load(cam+9)*(.5f*h-y-sy));
    Hit hit=stage.intersect(eye,ray,270.f);
    V radiance=stage.spray(stage.shade(hit,eye,ray,rx,ry),eye,ray,hit.t);
    float *p=out+4*ix;
    p[0]=radiance.x;p[1]=radiance.y;p[2]=radiance.z;p[3]=hit.t;
}
