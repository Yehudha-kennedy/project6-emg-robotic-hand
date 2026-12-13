#include <chrono>
#include <cstdio>
#include <cmath>
#include <ctime>
#include "control_emg.h"
int main(){
  emg::Control ctl;
  ctl.iniciar(1650,1650);
  float b[]={2,2},sd[]={0.1,0.1},p[]={60,6},a[]={6,60};
  ctl.calibrar(b,sd,p,a);
  if(!ctl.cal.valida) return 1;
  float wave[1000];
  for(int i=0;i<1000;i++) wave[i]=std::sin(0.62831853*i);
  volatile float sink=0;
  puts("wall_us_per_tick,cpu_us_per_tick");
  for(int block=-20;block<300;block++){
    auto t=std::chrono::steady_clock::now(); auto cpu=std::clock();
    for(int n=0;n<1000;n++){
      for(int k=0;k<10;k++){
        float x=wave[(10*n+k)%1000];
        ctl.muestra(1650+x*(n<200?100:3),1650+x*(n>=500 && n<700?100:3));
      }
      ctl.paso(false,0); sink+=ctl.cierre;
    }
    double c=(std::clock()-cpu)*1e3/CLOCKS_PER_SEC;
    double us=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count()/1000;
    if(block>=0) printf("%.9f,%.9f\n",us,c);
  }
  return !std::isfinite(sink);
}
