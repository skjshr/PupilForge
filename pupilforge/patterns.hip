// Object-space colour, microsurface roughness and slopes. Only the tangent
// component of a height gradient moves the shading normal. Filter in object
// units so the same patch stays on a moving model under a changing lens.
struct PFSample {
    float v;
    V g;  // slope per lattice interval
};

D float pfFade(float x){
    float t=sat(x);
    return t*t*(3.f-2.f*t);
}

D float pfNoiseCorner(unsigned key){
    key^=key>>16;
    key*=0x7feb352du;
    key^=key>>15;
    key*=0x846ca68bu;
    key^=key>>16;
    return float(key>>8)*(2.f/16777216.f)-1.f;
}

// Cubic interpolation and its analytic derivatives share all eight fetches.
// Fold distant octaves into the average before the lattice is undersampled.
D PFSample pfGrain(V p,V rate,float pixel,unsigned salt){
    float freq=fmaxf(rate.x,fmaxf(rate.y,rate.z));
    float keep=pfFade(1.48f-pixel*freq);
    if(keep<=0.f)return {0.f,{0.f,0.f,0.f}};
    V q=p*rate;
    // A power-of-two period also keeps integer conversion in range.
    V a={floorf(q.x),floorf(q.y),floorf(q.z)};
    V f=q-a;
    unsigned x=unsigned(int(a.x-floorf(a.x/1048576.f)*1048576.f))&1048575u;
    unsigned y=unsigned(int(a.y-floorf(a.y/1048576.f)*1048576.f))&1048575u;
    unsigned z=unsigned(int(a.z-floorf(a.z/1048576.f)*1048576.f))&1048575u;
    unsigned x0=x*0x8da6b343u+salt, x1=((x+1u)&1048575u)*0x8da6b343u+salt;
    unsigned y0=y*0xd8163841u, y1=((y+1u)&1048575u)*0xd8163841u;
    unsigned z0=z*0xcb1ab31fu, z1=((z+1u)&1048575u)*0xcb1ab31fu;
    float u=pfFade(f.x),v=pfFade(f.y),w=pfFade(f.z);
    float a0=pfNoiseCorner(x0+y0+z0), b0=pfNoiseCorner(x1+y0+z0)-a0;
    float a1=pfNoiseCorner(x0+y1+z0), b1=pfNoiseCorner(x1+y1+z0)-a1;
    float a2=pfNoiseCorner(x0+y0+z1), b2=pfNoiseCorner(x1+y0+z1)-a2;
    float a3=pfNoiseCorner(x0+y1+z1), b3=pfNoiseCorner(x1+y1+z1)-a3;
    float c0=a0+u*b0,c1=a1+u*b1,c2=a2+u*b2,c3=a3+u*b3;
    float d0=c0+v*(c1-c0),d1=c2+v*(c3-c2);
    float gx=(1.f-w)*(b0+v*(b1-b0))+w*(b2+v*(b3-b2));
    float gy=(c1-c0)*(1.f-w)+(c3-c2)*w;
    V slope={gx*f.x*(1.f-f.x),gy*f.y*(1.f-f.y),(d1-d0)*f.z*(1.f-f.z)};
    return {(d0+w*(d1-d0))*keep,slope*rate*(6.f*keep/freq)};
}

// Rotate the lattice away from planar cuts through the material.
D PFSample pfRock(V p,float rate,float pixel,unsigned seed){
    V x={.36f,.48f,-.80f},y={-.80f,.60f,0.f},z={.48f,.64f,.60f};
    V pos={dot(x,p),dot(y,p),dot(z,p)};
    PFSample s=pfGrain(pos,{rate,rate,rate},pixel,seed);
    s.g=x*s.g.x+y*s.g.y+z*s.g.z;
    return s;
}

D float pfLuma(V c){return .2126f*c.x+.7152f*c.y+.0722f*c.z;}

// A repeated RGB image. Texels are linear, origin top left. Interpolate across
// the wrap on each axis, including at negative coordinates and one-texel mips.
D void pfTexel(const float *src,int width,int height,float u,float v,float w,
               V &result,float &du,float &dv){
    u=(u-floorf(u))*width-.5f;
    v=(1.f-(v-floorf(v)))*height-.5f;
    float i=floorf(u),j=floorf(v);
    int x=int(i)<0?width-1:int(i),y=int(j)<0?height-1:int(j);
    int r=x+1==width?0:x+1, b=y+1==height?0:y+1;
    V a0=load(src+3*(y*width+x)), a1=load(src+3*(y*width+r));
    V b0=load(src+3*(b*width+x)), b1=load(src+3*(b*width+r));
    V hi=a0+(a1-a0)*(u-i),lo=b0+(b1-b0)*(u-i);
    result=result+(hi+(lo-hi)*(v-j))*w;
    du+=w*pfLuma((a1-a0)*(1.f-(v-j))+(b1-b0)*(v-j));
    dv+=w*pfLuma(hi-lo);
}

D void pfProject(const float *src,int width,int height,V p,V weights,
                 float layer,V &rgb,V &slope){
    if(weights.x>0.f)pfTexel(src,width,height,p.y,p.z,layer*weights.x,rgb,slope.y,slope.z);
    if(weights.y>0.f)pfTexel(src,width,height,p.x,p.z,layer*weights.y,rgb,slope.x,slope.z);
    if(weights.z>0.f)pfTexel(src,width,height,p.x,p.y,layer*weights.z,rgb,slope.x,slope.y);
}

D void pfImage(const float *textures,int id,V p,V n,float pixel,V &color,V &slope){
    const float *header=textures+4*id;
    const float *src=textures+int(header[0]);
    int width=int(header[1]),height=int(header[2]);
    float lod=fminf(header[3],log2f(fmaxf(1.f,pixel*fmaxf(float(width),float(height)))));
    int base=int(lod);
    for(int i=0;i<base;i++){
        src+=3*width*height;
        width=width>1?width/2:1;
        height=height>1?height/2:1;
    }
    V w=n*n;
    w=w*w;
    w=w*(1.f/(w.x+w.y+w.z));
    V tex={0,0,0};
    float fade=lod-base;
    pfProject(src,width,height,p,w,1.f-fade,tex,slope);
    if(fade>0.f){
        src+=3*width*height;
        pfProject(src,width>1?width/2:1,height>1?height/2:1,p,w,fade,tex,slope);
    }
    color=color*tex;
}

// Interpolate the authored UV chart and estimate its texel footprint from
// the two surface gradients. Degenerate or absent charts use triplanar mapping.
D bool pfUV(const float *tri,float u,float v,const float *textures,int id,
            float scale,float pixel,V &color,V &slope){
    float du=tri[20]-tri[18], dv=tri[21]-tri[19];
    float eu=tri[22]-tri[18], ev=tri[23]-tri[19];
    if(fabsf(du*ev-dv*eu)<1.e-16f)return false;
    V a=load(tri+3),b=load(tri+6),face=cross3(a,b);
    float area=dot(face,face);
    if(area<1.e-27f)return false;
    V row=cross3(b,face)/area,col=cross3(face,a)/area;
    V gu=row*du+col*eu,gv=row*dv+col*ev;
    float frequency=sqrtf(fmaxf(dot(gu,gu),dot(gv,gv)));
    V st={tri[18]+u*du+v*eu,tri[19]+u*dv+v*ev,0.f};
    pfImage(textures,id,st*scale,V{0,0,1},pixel*frequency,color,slope);
    slope=unit(gu)*slope.x+unit(gv)*slope.y;
    return true;
}

D void texture(const float *m,const float *textures,V p,V &n,V &color,
               float &rough,float footprint,const float *tri,float uHit,float vHit){
    int id=int(m[10]);
    if(id==0 && m[12]==0.f)return;
    p=p*m[11];
    float pixel=footprint*m[11];
    V g={0.f,0.f,0.f};
    if(id>=10){
        if(!pfUV(tri,uHit,vHit,textures,id-10,m[11],pixel,color,g))
            pfImage(textures,id-10,p,n,pixel,color,g);
    }else{
        float ink=0.f,shade=1.f,dr=0.f;
        if(id==1){
            // Timber sawn along X. Warp growth rings around an eccentric
            // core. The fine longitudinal grain follows the cut.
            PFSample warp=pfGrain(p,{1.7f,4.1f,4.1f},pixel,214u);
            PFSample streak=pfGrain(p,{4.2f,87.f,91.f},pixel,4125u);
            PFSample pore=pfGrain(p,{39.f,573.f,620.f},pixel,212u);
            float y=p.y+.071f, z=p.z-.133f;
            float r=sqrtf(y*y+.68f*z*z+.0001f);
            float phase=590.f*(r+.007f*warp.v)+.48f*streak.v;
            float visible=pfFade(1.35f-pixel*158.f);
            float line=.5f+.5f*sinf(phase);
            float late=line*line*line;
            ink=sat(.38f+.25f*warp.v+.31f*streak.v+.24f*pore.v
                    +.48f*visible*(late-.3125f));
            dr=.028f*streak.v+.054f*pore.v+.046f*visible*late;
            shade+=.09f*streak.v+.14f*pore.v-.12f*visible*(late-.3125f);
            V radial={0.f,y/r,.68f*z/r};
            g=streak.g*.050f+pore.g*.091f-radial*(visible*.067f*cosf(phase)*line*line);
        }else if(id==2 || id==5){
            // Weathered stone or cast concrete. The larger mineral patches
            // change albedo. Recessed pores affect both roughness and slope.
            PFSample base=pfRock(p,3.f,pixel,337u);
            PFSample flake=pfRock(p,13.8f,pixel,65432u);
            PFSample grit=pfGrain(p,{56.f,62.f,76.f},pixel,316u);
            PFSample pore=pfRock(p,237.f,pixel,570u);
            float air=pfFade(4.5f*(-pore.v-.45f));
            float tone=base.v+.55f*flake.v+.26f*grit.v;
            if(id==2){
                ink=pfFade(1.18f*tone+.11f);
                shade+=.12f*base.v+.22f*flake.v+.28f*grit.v+.18f*pore.v-.17f*air;
                g=base.g*.14f+flake.g*.22f+grit.g*.26f+pore.g*.18f;
            }else{
                ink=sat(.25f+.29f*tone+.19f*grit.v+.39f*air);
                shade+=.104f*base.v+.138f*flake.v+.17f*grit.v+.19f*pore.v-.34f*air;
                g=base.g*.038f+flake.g*.054f+grit.g*.082f+pore.g*(.13f+.33f*air);
            }
            dr=.107f*grit.v+.08f*pore.v+.092f*air;
        }else if(id==3){
            // Parallel abrasive marks. Fine scratches merge into a uniform
            // rough lobe as the camera recedes.
            PFSample brush=pfGrain(p,{2.4f,125.f,121.f},pixel,725u);
            PFSample stria=pfGrain(p,{21.f,984.f,1130.f},pixel,47u);
            PFSample wear=pfRock(p,5.7f,pixel,9167u);
            ink=sat(.109f+.14f*brush.v+.05f*wear.v);
            shade+=.068f*brush.v+.137f*stria.v+.032f*wear.v;
            dr=.062f*brush.v+.082f*stria.v+.048f*wear.v;
            g=brush.g*.049f+stria.g*.094f+wear.g*.012f;
        }else if(id==4){
            // Interlaced yarns, weighted across the surface without UV seams.
            PFSample dye=pfRock(p,8.7f,pixel,18u);
            PFSample fuzz=pfRock(p,190.f,pixel,564u);
            float visible=pfFade(1.18f-pixel*770.f);
            V phase=p*2640.f;
            V a={sinf(phase.x),sinf(phase.y),sinf(phase.z)};
            V b={cosf(phase.x),cosf(phase.y),cosf(phase.z)};
            V axis=n*n;
            float thread=dot(axis,{a.y*a.z,a.z*a.x,a.x*a.y});
            V slope={axis.y*a.z+axis.z*a.y,axis.z*a.x+axis.x*a.z,axis.x*a.y+axis.y*a.x};
            ink=sat(.28f+.17f*dye.v+.23f*fuzz.v+.39f*visible*thread);
            shade+=.056f*dye.v+.15f*fuzz.v+.17f*visible*thread;
            dr=.055f*fuzz.v-.03f*visible*thread;
            g=fuzz.g*.16f+b*slope*(visible*.33f);
        }else if(id==6 || id==9){
            // A distorted 3D contour gives translucent veins continuity
            // across the top, sides and rounded edges of a cut slab.
            PFSample cloud=pfRock(p,2.3f,pixel,728u);
            PFSample fold=pfRock(p,8.8f,pixel,414u);
            PFSample grain=pfRock(p,53.f,pixel,30u);
            float u=.89f*p.x-.43f*p.y+.24f*p.z;
            float phase=11.f*u+4.8f*cloud.v+1.35f*fold.v+.38f*grain.v;
            float d=fabsf(sinf(phase));
            float core=pfFade(1.28f-pixel*72.f)*(1.f-pfFade(d*10.f));
            float edge=pfFade(1.17f-pixel*28.f)*(1.f-pfFade(d*3.f));
            if(id==6){
                ink=sat(.14f+.12f*cloud.v+.08f*fold.v+.33f*edge+.48f*core);
                shade+=.066f*grain.v+.082f*cloud.v;
                dr=.027f*grain.v+.039f*core;
                g=fold.g*.016f+grain.g*(.018f+.017f*core);
            }else{
                float frost=pfFade(.85f*cloud.v+.62f*fold.v+.34f*grain.v);
                ink=sat(.18f+.68f*frost+.44f*core);
                dr=.17f*frost+.084f*core+.023f*grain.v;
                g=cloud.g*.068f+fold.g*.117f+grain.g*(.026f+.14f*frost);
            }
        }else{
            PFSample micro=pfRock(p,174.f,pixel,1045u);
            if(id==7){
                // Slight pooling in a fired glaze and sparse oxide flecks.
                PFSample glaze=pfRock(p,19.f,pixel,562u);
                float fleck=pfFade(6.f*(micro.v-.61f));
                ink=sat(.082f+.092f*glaze.v+.58f*fleck);
                dr=.024f*glaze.v+.032f*micro.v+.054f*fleck;
                shade-=.24f*fleck;
                g=glaze.g*.022f+micro.g*.036f;
            }else if(id==8){
                PFSample wear=pfRock(p,7.f,pixel,881u);
                ink=sat(.21f+.17f*micro.v+.24f*wear.v);
                dr=.096f*micro.v+.10f*wear.v;
                shade+=.17f*micro.v+.12f*wear.v;
                g=micro.g*.14f+wear.g*.037f;
            }else{
                g=micro.g*.095f;
            }
        }
        V tinted=(color+(load(m+13)-color)*ink)*shade;
        color={sat(tinted.x),sat(tinted.y),sat(tinted.z)};
        if(dr!=0.f)rough=fmaxf(.012f,sat(rough+dr));
    }
    if(m[12]>0.f){
        V tangent=g-n*dot(n,g);
        n=unit(n-tangent*m[12]);
    }
}
