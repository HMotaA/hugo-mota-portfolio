// Replica's own gradient boosting for grouped binomial data. Each municipality stands for two weighted rows.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define MINLEAF 20
#define LR 0.05
typedef struct { int n,p; const double*x; const double*k; const double*w; } D;   // x column-major n x p
typedef struct { const D*d; const int*use; int depth; double*F; int*ord; int*tmp; double*r; double*h; unsigned char*left; int*all; int nall; int*allt; int nin;} S;
static void grow(S*s,int lo,int hi,int alo,int ahi,int depth){
  const D*d=s->d; int n=s->nin,p=d->p,m=hi-lo; double sw=0,sr=0,sh=0;
  int*o=s->ord; for(int i=lo;i<hi;i++){int j=o[i];sw+=d->w[j];sr+=s->r[j];sh+=s->h[j];}
  double best=0,thr=0;int bf=-1,bp=0;
  if(depth<s->depth && m>=2*MINLEAF) for(int f=0;f<p;f++){
    const int*of=o+(size_t)f*n; const double*x=d->x+(size_t)f*d->n; double wl=0,rl=0;
    for(int i=lo;i<hi-1;i++){int j=of[i];wl+=d->w[j];rl+=s->r[j];int c=i-lo+1;
      if(c<MINLEAF)continue; if(m-c<MINLEAF)break;
      double a=x[j],b=x[of[i+1]]; if(b<=a+1e-7)continue;
      double df=sw*rl-wl*sr,g=df*df/(wl*(sw-wl));
      if(g>best){best=g;bf=f;bp=i+1;thr=0.5*(a+b);}}}
  if(bf<0){double v=sh>1e-150?LR*sr/sh:0; for(int i=alo;i<ahi;i++)s->F[s->all[i]]+=v; return;}
  const double*xb=d->x+(size_t)bf*d->n;
  int q=0,t=0; for(int i=alo;i<ahi;i++){int j=s->all[i]; int l=xb[j]<=thr; s->left[j]=l; if(l)s->all[alo+q++]=j; else s->allt[t++]=j;}
  memcpy(s->all+alo+q,s->allt,t*sizeof(int));
  int last=depth+1>=s->depth; for(int f=0;f<(last?1:p);f++){int*of=o+(size_t)f*n;int a=lo,b=0;for(int i=lo;i<hi;i++){int j=of[i];if(s->left[j])of[a++]=j;else s->tmp[b++]=j;}memcpy(of+a,s->tmp,b*sizeof(int));}
  grow(s,lo,bp,alo,alo+q,depth+1); grow(s,bp,hi,alo+q,ahi,depth+1);
}
// continue a fit by nt trees. F holds the state for all rows; use[j]=1 for training rows
static void advance(const D*d,const int*sorted,const int*use,int depth,double*F,int nt,int*wi,double*wd,unsigned char*wc){
  int n=d->n,p=d->p,nin=0; for(int j=0;j<n;j++)nin+=use[j]==1;
  int*base=wi,*ord=wi+n*p,*tmp=ord+n*p,*all=tmp+n,*allt=all+n;
  for(int f=0;f<p;f++){int c=0;for(int i=0;i<n;i++){int j=sorted[f*n+i];if(use[j]==1)base[f*nin+c++]=j;}}
  S s={d,use,depth,F,ord,tmp,wd,wd+n,wc,all,n,allt,nin};
  for(int t=0;t<nt;t++){memcpy(ord,base,sizeof(int)*nin*p);for(int j=0;j<n;j++)all[j]=j;
    for(int j=0;j<n;j++){double q=1/(1+exp(-F[j]));s.r[j]=d->k[j]-d->w[j]*q;s.h[j]=d->w[j]*q*(1-q);}
    grow(&s,0,nin,0,n,0);}
}
static double f0(const D*d,const int*use){double a=0,b=0;for(int j=0;j<d->n;j++)if(use[j]==1){a+=d->k[j];b+=d->w[j];}return log(a/(b-a));}
void fit_fixed(int n,int p,const double*x,const int*sorted,const double*k,const double*w,const int*use,int depth,int trees,double*F){
  D d={n,p,x,k,w};int*wi=malloc(sizeof(int)*(2*n*p+4*n));double*wd=malloc(sizeof(double)*2*n);unsigned char*wc=malloc(n);
  double f=f0(&d,use);for(int j=0;j<n;j++)F[j]=f;advance(&d,sorted,use,depth,F,trees,wi,wd,wc);free(wi);free(wd);free(wc);}
// group[j] in 0..G-1; hold out group g; tune on the other groups; F = log-odds for all rows from the final fit
void fit_tuned(int n,int p,const double*x,const int*sorted,const double*k,const double*w,const int*group,int G,int g,double*F,int*info){
  D d={n,p,x,k,w};int*wi=malloc(sizeof(int)*(2*n*p+4*n));double*wd=malloc(sizeof(double)*2*n);unsigned char*wc=malloc(n);
  int*use=malloc(sizeof(int)*n);double*FF=malloc(sizeof(double)*n*G);double bd=0;int bdep=0,btr=0;
  for(int dep=2;dep<=3;dep++){
    double prev=INFINITY;int tr=0;
    for(int h=0;h<G;h++)if(h!=g){for(int j=0;j<n;j++)use[j]=group[j]!=g&&group[j]!=h;double f=f0(&d,use);for(int j=0;j<n;j++)FF[h*n+j]=f;}
    while(tr<2000){double dev=0;
      for(int h=0;h<G;h++)if(h!=g){for(int j=0;j<n;j++)use[j]=group[j]!=g&&group[j]!=h;double*f=FF+h*n;advance(&d,sorted,use,dep,f,50,wi,wd,wc);
        for(int j=0;j<n;j++)if(group[j]==h){double q=1/(1+exp(-f[j]));if(q<1e-12)q=1e-12;if(q>1-1e-12)q=1-1e-12;dev-=2*(k[j]*log(q)+(w[j]-k[j])*log(1-q));}}
      if(dev>=prev)break; prev=dev;tr+=50;}
    if(bdep==0||prev<bd){bd=prev;bdep=dep;btr=tr;}}
  for(int j=0;j<n;j++)use[j]=group[j]!=g;
  fit_fixed(n,p,x,sorted,k,w,use,bdep,btr,F);info[0]=bdep;info[1]=btr;
  free(wi);free(wd);free(wc);free(use);free(FF);}
