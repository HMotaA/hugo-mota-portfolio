/* Gradient boosting for grouped binomial counts, as scikit-learn documents it: each municipality is two weighted rows
   (events, non-events) with the same inputs, so the pair always falls on the same side; min leaf 40 rows = 20 municipalities.
   Splits: weighted Friedman gain; leaves: one Newton step; midpoint thresholds. Prediction on test rows every `step` trees. */
#include <stdlib.h>
#include <math.h>
typedef struct {int n,p,nt,minl; double *x,*xt,*w,*r,*pr,*f,*ft,lr; int *ord;} S;
static void grow(S*s,char*in,char*it,int depth){
  double W=0,R=0,V=0;int c=0,i,j;
  for(i=0;i<s->n;i++) if(in[i]){c++;W+=s->w[i];R+=s->r[i];V+=s->w[i]*s->pr[i]*(1-s->pr[i]);}
  double best=1e-12,thr=0;int bj=-1;
  if(depth>0&&c>=2*s->minl) for(j=0;j<s->p;j++){double wl=0,rl=0;int cl=0,prev=-1;
    for(int a=0;a<s->n;a++){i=s->ord[a+j*s->n]; if(!in[i])continue; double v=s->x[i+j*s->n];
      if(prev>=0&&cl>=s->minl&&c-cl>=s->minl){double u=s->x[prev+j*s->n]; if(v>u+1e-7){double wr=W-wl,d=rl/wl-(R-rl)/wr,g=wl*wr/W*d*d; if(g>best){best=g;bj=j;thr=(u+v)/2;}}}
      wl+=s->w[i];rl+=s->r[i];cl++;prev=i;}}
  if(bj<0){double g=fabs(V)<1e-150?0:s->lr*R/V; for(i=0;i<s->n;i++)if(in[i])s->f[i]+=g; for(i=0;i<s->nt;i++)if(it[i])s->ft[i]+=g; return;}
  char*a=malloc(s->n),*b=malloc(s->n),*at=malloc(s->nt+1),*bt=malloc(s->nt+1);
  for(i=0;i<s->n;i++){int l=s->x[i+bj*s->n]<=thr;a[i]=in[i]&&l;b[i]=in[i]&&!l;}
  for(i=0;i<s->nt;i++){int l=s->xt[i+bj*s->nt]<=thr;at[i]=it[i]&&l;bt[i]=it[i]&&!l;}
  grow(s,a,at,depth-1);grow(s,b,bt,depth-1);free(a);free(b);free(at);free(bt);}
void gbm(int*n,int*p,int*nt,double*x,double*xt,double*k,double*N,int*ord,int*depth,int*trees,int*step,int*minl,double*lr,double*out){
  S s={*n,*p,*nt,*minl,x,xt,N,malloc(*n*8),malloc(*n*8),malloc(*n*8),malloc((*nt+1)*8),*lr,ord};int i,t;double K=0,W=0;
  char*in=malloc(*n),*it=malloc(*nt+1);for(i=0;i<*n;i++){K+=k[i];W+=N[i];in[i]=1;}for(i=0;i<*nt;i++)it[i]=1;
  for(i=0;i<*n;i++)s.f[i]=log(K/(W-K));for(i=0;i<*nt;i++)s.ft[i]=log(K/(W-K));
  for(t=1;t<=*trees;t++){for(i=0;i<*n;i++){s.pr[i]=1/(1+exp(-s.f[i]));s.r[i]=k[i]-N[i]*s.pr[i];}grow(&s,in,it,*depth);
    if(t%*step==0)for(i=0;i<*nt;i++)out[i+(t/ *step-1)**nt]=s.ft[i];}
  free(s.r);free(s.pr);free(s.f);free(s.ft);free(in);free(it);}
