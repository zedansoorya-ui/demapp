// gcc -O3 -march=native -ffast-math -shared -fPIC -o libcore.so core.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
// Weighted box search. t (days, from 0), y = w*(1-f), w = 1/sigma^2, n points (1-h bins).
// periods p[np]; bin width bw days; widths (in bins) wd[nw]. Writes best snr per period + best phase/width.
void bls(const float*t,const float*y,const float*w,int n,const double*p,int np,float bw,const int*wd,int nw,
         float*snr,float*t0,int8_t*iw){
  int cap=(int)(p[0]>p[np-1]?p[0]/bw:p[np-1]/bw)+64;
  float*h=aligned_alloc(64,((cap*2*4)/64+2)*64); int32_t*ix=aligned_alloc(64,((n*4)/64+2)*64);
  float*cy=malloc(4*(cap+1)),*cw=malloc(4*(cap+1));
  for(int k=0;k<np;k++){
    float f=(float)(1.0/p[k]); int nb=(int)(p[k]/bw); if(nb<8)nb=8; float fnb=nb;
    for(int i=0;i<n;i++){float c=t[i]*f; c-=floorf(c); int j=(int)(c*fnb); ix[i]=j<nb?j:nb-1;}
    memset(h,0,(nb+32)*8);
    for(int i=0;i<n;i++){float*q=h+2*ix[i]; q[0]+=y[i]; q[1]+=w[i];}
    int mx=wd[nw-1]; for(int j=0;j<mx&&j<nb;j++){h[2*(nb+j)]=h[2*j];h[2*(nb+j)+1]=h[2*j+1];}
    float best=0;int bj=0,bi=0;
    for(int a=0;a<nw;a++){int W=wd[a]; if(W*3>nb&&a>0)break; double sy=0,sw=0;
      for(int j=0;j<W;j++){sy+=h[2*j];sw+=h[2*j+1];}
      for(int j=0;j<nb;j++){
        if(sy>0&&sw>0){float s2=sy*sy/sw; if(s2>best){best=s2;bj=j;bi=a;}}
        sy+=h[2*(j+W)]-h[2*j]; sw+=h[2*(j+W)+1]-h[2*j+1];
      }}
    snr[k]=sqrtf(best); t0[k]=(bj+0.5f*wd[bi])/fnb*p[k]; iw[k]=bi;
  }
  free(h);free(ix);free(cy);free(cw);
}
