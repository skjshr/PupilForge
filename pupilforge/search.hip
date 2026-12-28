// Included after camera.hip. A workgroup owns 8 scanlines of one candidate.
// The coarse pass visits a deterministic, stratified subset. Dense mode uses every pixel.
D float level8(float x,const float *table){
    return table[(int)(sat(x)*255+.5f)];
}
template<bool fresh> D void evaluate(float* out,const Basis* pixels,const float* opts,
    const float* curve,int stride,const float* scene,const float* p,const float* spans,
    const float* beads,const float* irradiance){
    int tid=threadIdx.y*16+threadIdx.x;
    int band=blockIdx.x;
    int job=blockIdx.y;
    const float *v=opts+5*job;
    float4 a=make_float4(0,0,0,0);
    int start=band*2880, length=2880;
    if(!fresh && stride>1){
        start=(band==0?0:band==1?24:band==2?36:52)*2880;
        length=(band==0?24:band==1?12:band==2?16:28)*2880;
    }
    for(int k=tid*stride;k<length;k+=128*stride){
        int jitter=((k/stride*13+band*7)^(k/stride>>2))&(stride-1);
        int index=start+k+jitter;
        V c;
        if(fresh){
            c=trace(index%360,index/360,nullptr,scene,p,spans,beads,irradiance,v);
        }else{
            Basis s=pixels[index];
            V y=s.fixed+s.film*v[0]+s.sparkle*v[1]+s.reflection*v[2];
            c=display(y,s.glow,s.aux,v[3]*s.vignette,v[4],curve);
        }
        const float *levels=curve+33*33*33*3;
        float l=floorf(.299f*level8(c.x,levels)+.587f*level8(c.y,levels)+.114f*level8(c.z,levels)+.5f);
        a.x+=l;a.y+=l*l;a.z+=(l>=210);a.w+=(l>=250);
    }
    __shared__ float4 partial[128];
    partial[tid]=a;
    __syncthreads();
    for(int step=64;step!=0;step>>=1){
        if(tid<step){
            float4 b=partial[tid+step];
            a.x+=b.x;a.y+=b.y;a.z+=b.z;a.w+=b.w;
            partial[tid]=a;
        }
        __syncthreads();
    }
    if(tid==0)((float4*)out)[job*gridDim.x+band]=a;
}
extern "C" __global__ void metrics(float* out,const Basis* pixels,const float* opts,
                                   const float* curve,const float* config){
    evaluate<false>(out,pixels,opts,curve,(int)config[0],nullptr,nullptr,nullptr,nullptr,nullptr);
}
extern "C" __global__ void retrace(float* out,const float* a,const float* p,const float* spans,
                                  const float* beads,const float* irradiance,const float* opts){
    evaluate<true>(out,nullptr,opts,p+25,1,a,p,spans,beads,irradiance);
}
