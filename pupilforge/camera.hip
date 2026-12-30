// HIPRTC. Pupil rays in car coordinates, metres. Radiance cache stores linear RGB + distance.
#define D __device__ inline
struct V{
    float x,y,z;
    D V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    D V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    D V operator*(float a)const{return {x*a,y*a,z*a};}
    D V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
};
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D float sat(float a){return fminf(1.f,fmaxf(0.f,a));}
D V unit(V a){return a*rsqrtf(dot(a,a));}
D V load(const float* p){return {p[0],p[1],p[2]};}
D float sq(float a){return a*a;}
D float rand2(int x,int y){
    unsigned int q=unsigned(x)*0x4a39b70du+unsigned(y)*0x12fad5c9u;
    q^=q>>16;q*=0x7feb352du;q^=q>>15;
    return (q&65535u)/32767.5f-1;
}
D float noise(float x,float y){
    int i=floorf(x),j=floorf(y); x-=i;y-=j;
    x=x*x*(3-2*x);y=y*y*(3-2*y);
    return (rand2(i,j)*(1-x)+rand2(i+1,j)*x)*(1-y)+(rand2(i,j+1)*(1-x)+rand2(i+1,j+1)*x)*y;
}
D float wrap(float x){return x-floorf(x);}
D float phase(float a){return wrap(a/1.43f)*1.43f;}
D float passage(float u,float v,float t,float pivot,float length=.816f){
    float a=pivot-u,b=v-.007f,rr=a*a+b*b;
    if(rr<.135f*.135f||rr>length*length)return 2;
    float q=(atan2f(b,a)-.056f)/1.51f;
    if(q<0||q>1)return 2;
    float f=acosf(1-2*q)*.31830989f;
    float g=1-f;
    return fminf(phase(t-.63f*f),phase(t-.63f-.66f*g));
}
D float fresnel(float c,float ior){
    float t=1-(1-c*c)/(ior*ior);
    if(t<=0)return 1;
    float k=sqrtf(t);
    return .5f*(sq((c-ior*k)/(c+ior*k))+sq((ior*c-k)/(ior*c+k)));
}
// The right door glass leans inward above the sill. Compare intersections
// with the two panes before testing the bead grid or tracing cabin glints.
D V doorPoint(){return {.634f,.426f,.92f};}
D V doorNormal(){return unit({1,0,.148f});}
D bool doorFirst(V eye,V ray,float wind){
    V side=doorNormal();
    float c=dot(ray,side);
    return c>.01f && (wind<=0 || dot(doorPoint()-eye,side)<wind*c);
}
struct View{
    const float* a;
    int w,h;
    V right,up,forward;
    float f;
    D V at(float x,float y)const{
        x=fminf(w-1.01f,fmaxf(0.f,x));y=fminf(h-1.01f,fmaxf(0.f,y));
        int ix=(int)x,iy=(int)y;
        const float* p=a+4*(iy*w+ix);
        float u=x-ix,v=y-iy;
        return (load(p)*(1-u)+load(p+4)*u)*(1-v)+(load(p+w*4)*(1-u)+load(p+w*4+4)*u)*v;
    }
    D V sample(V dir)const{
        float z=dot(dir,forward);
        if(z<=0)return {.005f,.004f,.003f};
        float x=dot(dir,right)*f/z+w*.5f-.5f;
        float y=-dot(dir,up)*f/z+h*.5f-.5f;
        if(x<0||x>w-1||y<0||y>h-1){
            float k=sat(dir.z*2+.36f);
            return V{.004f,.004f,.004f}+V{.037f,.039f,.044f}*k;
        }
        return at(x,y);
    }
};
D V through(V r,V normal,float n){
    float c=dot(normal,r), disc=1-n*n*(1-c*c);
    if(disc<=0||c<0)return r-normal*(2*c);
    return r*n+normal*(sqrtf(disc)-n*c);
}
// Interactive mode only. Sample the display transform on a logarithmic 33^3 grid.
D V tone(V v,const float *lut){
    float x=32*sat(log2f(fmaxf(v.x,.000061035f))/20+.7f);
    float y=32*sat(log2f(fmaxf(v.y,.000061035f))/20+.7f);
    float z=32*sat(log2f(fmaxf(v.z,.000061035f))/20+.7f);
    int r=fminf(31,x),g=fminf(31,y),b=fminf(31,z);
    x-=r;y-=g;z-=b;
    lut+=3*(r*1089+g*33+b);
    V c={0,0,0};
    for(int i=0;i<2;i++)for(int j=0;j<2;j++){
        const float* line=lut+3*(i*1089+j*33);
        c=c+(load(line)*(1-z)+load(line+3)*z)*((i?x:1-x)*(j?y:1-y));
    }
    return c;
}
D V display(V result,V glow,V factors,float exposure,float density,const float* lut){
    V haze={.0744f,.0688f,.0604f};
    float fog=factors.x*density;
    V lights={fmaxf(0,result.x-.075f),fmaxf(0,result.y-.075f),fmaxf(0,result.z-.075f)};
    result=(result+lights*factors.y)*(1-.81f*fog)+haze*fog+glow*(.64f*density);
    float l=dot(result,{.299f,.587f,.114f});
    float k=factors.z;
    result=result*(1+.69f*k/(1+15*l))+V{.0015f,.0016f,.00174f}*k;
    result=tone(result*V{.96f,1.025f,1.018f}*exposure,lut);
    float base=.09f*dot(result,{.299f,.587f,.114f})*1.095f-.036f;
    return result*.99645f+V{base,base,base};
}
struct Basis {V fixed,film,sparkle,reflection,glow,aux;float vignette;};
D V trace(int x,int y,float *out,const float *a,const float *p,
          const float *spans,const float *beads,const float *irradiance,const float* controls){
    int w=p[0],h=p[1];
    int dst=y*w+x;
    bool fast=p[22]>0;
    if(fast){
        float radius=(sq(x+.5f-w*.5f)+sq(y+.5f-h*.5f))*4/(w*w+h*h);
        x=(int)(x+.5f-.035f*radius*(x+.5f-w*.5f));
        y=(int)(y+.5f-.035f*radius*(y+.5f-h*.5f));
    }
    int i=y*w+x;
    V origin=load(p+3),rt=load(p+6),up=load(p+9),look=load(p+12);
    View scene{a,w,h,rt,up,look,p[15]};
    V src=load(a+4*i),sum={0,0,0};
    V ray=unit(look*scene.f+rt*(x+.5f-w*.5f)+up*(h*.5f-y-.5f));
    V N=unit({0,.75f,.47f}),T={0,-N.z,N.y},base={0,1.12f,.729f};
    float c=dot(ray,N),d=dot(base-origin,N)/c;
    bool side=p[18]<-1.f && doorFirst(origin,ray,d);
    if(side){
        N=doorNormal();
        T={-N.z,0,N.x};
        base=doorPoint();
        c=dot(ray,N);
        d=dot(base-origin,N)/c;
    }
    V hit=origin+ray*d;
    float u=side?base.y-hit.y:hit.x,v=dot(hit-base,T),z=a[4*i+3];
    V result=src;
    V df={},ds={},dr={};
    bool bake=p[22]==2;
    if(d>0 && v>.001f && v<(side?.78f:p[18]<0?1.248f:1.14f) && fabsf(u)<.912f-.0995f*v && z>d-.006f){
        float R=fresnel(c,1.516f);
        V ref=ray-N*(2*c);
        V dash=hit+ref*((.835f-hit.z)/fminf(-.01f,ref.z));
        V bounce=side?V{}:scene.sample(unit(dash-origin));
        float mask=sat((dash.y-.16f)*9)*sat((1.02f-dash.y)*12)*sat((.855f-fabsf(dash.x))*14);
        bounce=V{fminf(.11f,bounce.x),fminf(.11f,bounce.y),fminf(.11f,bounce.z)}*mask;
        V glass=through(ray,N,1/1.516f);
        V shift=(glass*(1/dot(glass,N))-ray*(1/c))*.0046f;
        V direct=scene.sample(ray+shift*(1/fmaxf(z,1.f)));
        // Footprint of rain-roughened asphalt, advected at 25 m/s on the opening straight.
        float road=sat((.16f-fabsf(origin.z+ray.z*z))*9)*sat((z-2.4f)*2)*sat((42-z)*.1f);
        if(road>0&&p[18]>0){
            float X=origin.x+ray.x*z-.10f,Y=origin.y+ray.y*z+25*(p[2]+.12f);
            float puddle=noise(X*3,Y*1.23f);
            float slope=0.f,grain=0.f;
            for(int k=0;k<6;k++){
                float q=Y+k*.071f;
                slope+=noise(X*10,q*6)+.46f*noise(X*37,q*18);
                grain+=noise(X*74,q*29);
            }
            float scale=road*(.9f-.38f*puddle)*sat(12/z)*p[18];
            float ox=scale*(slope*.78f+grain*.54f)*(fast?1.f/3:1.f);
            float oy=scale*(slope*1.86f+grain*1.72f)*(fast?1.f/3:1.f);
            V wet=scene.at(x+ox,y+oy)*.52f+scene.at(x-ox*.72f,y-oy*.67f)*.28f+direct*.2f;
            direct=direct*(1-road)+wet*(road*(1+scale*(.17f*puddle+.039f*grain+.028f*slope)));
        }
        V pool=load(irradiance+3*i);
        float reach=p[18]<0?.949f:.816f;
        float pivot=p[18]<0?.55f:.662f;
        float age=fminf(passage(u,v,p[2],pivot,reach),passage(u,v,p[2],-.080f,reach));
        float radial=sqrtf(sq(u-(u>-.08f?pivot:-.08f))+sq(v-.007f));
        float film=side?0.f:expf(-age*5.f)*(.48f+.28f*noise(radial*990.f,3.f)+.17f*noise(radial*167.f,9.f));
        V shiftFilm=(pool*.046f-direct*.038f)*film*((1-R*R))*V{.976f,.995f,.990f};
        film*=controls[0];
        direct=direct*(1-.038f*film)+pool*(film*.046f);
        V ghost=scene.at(x+1.6f*ray.x,y+3.2f*c);
        V dry=(direct*(1-R*R)+ghost*(R*R))*V{.976f,.995f,.990f};
        // Light immediately behind the drop comes from its refracted cone.
        int count=(int)p[16];
        float seed=wrap((x*.06711056f+y*.00583715f)*52.982f);
        for(int j=0;j<count;++j){
            float ph=j*2.399963f+6.283185f*seed;
            float r=sqrtf((j+.5f)/count)*p[17];
            V delta=rt*(r*cosf(ph))+up*(r*sinf(ph));
            V eye=origin+delta,view=unit(ray-delta*.10f);
            V h0=eye+view*(dot(base-eye,N)/dot(view,N))+shift;
            float U=side?base.y-h0.y:h0.x,H=dot(h0-base,T);
            int cell=(int)floorf((U+1)*125)+(int)floorf(H*125)*256;
            float best=-1;
            V normal=N;
            for(int row=-256;row<=256;row+=256){
                int k=cell+row;
                if(k<1||k>=256*160-2)continue;
                for(int bi=(int)spans[k-1];bi<(int)spans[k+2];++bi){
                    const float* b=beads+8*bi;
                    float dx=U-b[0],dy=H-b[1];
                    float X=(dx*b[5]-dy*b[4])/b[2],Y=(dx*b[4]+dy*b[5])/b[3];
                    float s=1-X*X-Y*Y;
                    if(s<=0)continue;
                    float t=p[2]+(.404f/24.f)*(wrap(seed+j*.618034f)-.5f);
                    float age=fminf(passage(b[0],b[1],t,pivot,reach),passage(b[0],b[1],t,-.080f,reach));
                    // No wiper crosses the side glass. Only sheltered
                    // droplets survive the slipstream along the door.
                    float growth=side?(b[6]>=-1.f&&b[6]<.48f?.74f:0.f):sat((age-b[6])*40);
                    if(s<1-growth||s<best)continue;
                    best=s;
                    float gx=X*(2*b[7]),gy=Y*(2*b[7]*b[2]/b[3]);
                    float along=gx*b[5]+gy*b[4];
                    normal=unit(N+(side?V{0,-along,0}:V{along,0,0})+T*(gy*b[5]-gx*b[4]));
                }
            }
            V sample=dry;
            if(best>0){
                V water=through(view,N,1/1.333f);
                V exitRay=through(water,normal,1.333f);
                float cr=sat(dot(water,normal));
                V bent=scene.sample(exitRay);
                float f=fresnel(cr,1/1.333f);
                V internal=water-normal*(2*cr);
                V returned=internal-N*(2*dot(internal,N));
                V light=scene.sample(returned);
                // A reflected ray may return into the cabin or meet the pane again.
                float rim=sat(1-best*1.52f);
                float glint=sq(sat(.55f+.58f*normal.x+.33f*normal.z));
                float facet=expf(-13*sq(normal.x-.38f)-15*sq(normal.z-.75f));
                V focus=pool*.78f+V{1,1,1}*(.22f*dot(pool,{.32f,.55f,.13f}));
                V spark=focus*((.034f+rim*.24f)*glint+facet*.84f);
                sample=bent*(1-f)+light*(f*.63f)+dry*.12f+spark*controls[1];
                if(bake){ds=ds+spark;df=df+shiftFilm*.12f;}
                sample=V{fminf(16.f,sample.x),fminf(16.f,sample.y),fminf(16.f,sample.z)};
            }else if(bake)df=df+shiftFilm;
            sum=sum+sample;
        }
        float rho=2*R/(1+R);
        result=sum*((1-rho)/count)+bounce*(rho*controls[2]);
        if(bake){df=df*((1-rho)/count);ds=ds*((1-rho)/count);dr=bounce*rho;}
    }
    if(fast){
        const float* aux=irradiance+3*(w*h+i);
        V glow=load(aux), factors=load(aux+w*h*3);
        float radius=(sq(x+.5f-w*.5f)+sq(y+.5f-h*.5f))*4/(w*w+h*h);
        if(bake){
            ((Basis*)out)[dst]={result,df,ds,dr,glow,factors,1-.123f*radius};
            return result;
        }
        result=display(result,glow,factors,controls[3]*(1-.123f*radius),controls[4],p+25);
    }
    return result;
}
// The city kernels reuse the math helpers above. Compile the windshield
// entry only for the separate optics module.
#if !defined(PF_CLAY_ONLY) && !defined(PF_LIT_ONLY)
extern "C" __global__ void camera(float *out,const float *a,const float *p,
                                const float *spans,const float *beads,const float *irradiance){
    int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
    if(x>=p[0]||y>=p[1])return;
    float controls[]={p[19],p[20],p[21],p[22]>0?p[23]:0,p[22]>0?p[24]:0};
    V result=trace(x,y,out,a,p,spans,beads,irradiance,controls);
    if(p[22]==2)return;
    int dst=y*(int)p[0]+x;
    out[dst*3]=result.x;out[dst*3+1]=result.y;out[dst*3+2]=result.z;
}
#endif
