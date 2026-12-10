#include <Arduino.h>
#include <ESP32Servo.h>
#include <math.h>

// Dos AD8232, sin LO. Prototipos de envolvente de dos canales.
const int PIN_EMG[2]={34,35}, PIN_SERVO[5]={23,22,21,19,18};
const int ANG_ABIERTO[5]={150,30,30,30,30};
const int ANG_CERRADO[5]={30,150,150,150,150};
const int PIN_BOTON=0, ASIGNACION=0; // Entrada GPIO0 solo para parada/aborto; el inicio es automatico.
// Indicadores independientes: reposo, puno, abrir, medio, pulgar.
const int PIN_LEDS[5]={32,33,26,27,14};
const uint32_t ESPERA_INICIAL_MS=10000;
uint32_t inicioEspera=0;
bool inicioAutomatico=true;
void indicadoresLED(int activo, bool todos=false){
  for(int i=0;i<5;i++) digitalWrite(PIN_LEDS[i],(todos || i==activo)?HIGH:LOW);
}
const float FRAC_CIERRE=0.25f, FRAC_APERTURA=0.30f, K_REPOSO=2.0f;
const int REP=3;
const int RELAX=0, PUNO=1, ABRIR=2, MEDIO=3, DUDOSO=5;
// Pulgar: prototipo separado; no modifica la escala ni los umbrales originales.
const int PULGAR=4;
float muestrasPulgar[REP][2];
int repPulgar=0, aciertosPulgar=0;
float centroPulgar[2], radioPulgar=0;
bool pulgarValido=false;
const float SOS[4][5]={
 {0.051199793f,0.102399586f,0.051199793f,-1.061389644f,0.619519613f},
 {1,-2,1,-1.581030677f,0.759694979f},
 {0.963653884f,-1.791965444f,0.963653884f,-1.791965444f,0.927307768f},
 {0.963653884f,-1.404946898f,0.963653884f,-1.404946898f,0.927307768f}
};
struct Canal {float z[4][2]; float env;};
Canal ch[2];
Servo servos[5];
float base[2], ruido[2], escala[2], um[2];
float muestras[4][REP][2], centro[4][2], radio[4];
int aciertos[4], ic=0, io=1;
int fase=RELAX, modo=3, pred=RELAX, pose=ABRIR, candidato=RELAX, cuenta=0;
int ultimo[5]={-1,-1,-1,-1,-1};
bool calibrando=false, listo=false, parada=true, conectado=false, aborto=false;
bool armado=false;
uint32_t t_muestra=0, fin_fase=0, ultimoCambio=0, ultimoServo=0;
int reposoCuenta=0, ciclo=0, imp=0;

void detener(){
  indicadoresLED(-1);
  for(int i=0;i<5;i++) if(servos[i].attached()) servos[i].detach();
  conectado=false; parada=true; armado=false; cuenta=0; reposoCuenta=0;
}
void mover(){
  if(!conectado || parada) return;
  for(int i=0;i<5;i++){
    bool doblar=pose==PUNO || (pose==MEDIO && i==2) || (pose==PULGAR && i==0);
    int a=doblar?ANG_CERRADO[i]:ANG_ABIERTO[i];
    if(a!=ultimo[i]){servos[i].write(a); ultimo[i]=a; ultimoServo=millis(); return;}
  }
}
void habilitar(){
  if(!listo || calibrando) return;
  pose=ABRIR; armado=false; reposoCuenta=0; cuenta=0;
  for(int i=0;i<5;i++){
    servos[i].setPeriodHertz(50); servos[i].attach(PIN_SERVO[i],500,2400); ultimo[i]=-1;
  }
  conectado=true; parada=false; ultimoCambio=ultimoServo=millis();
}
void boton(){
  static int crudo=HIGH, estable=HIGH;
  static uint32_t desde=0;
  int a=digitalRead(PIN_BOTON);
  if(a!=crudo){crudo=a; desde=millis();}
  if(a!=estable && millis()-desde>=50){
    estable=a;
    if(a==LOW){inicioAutomatico=false; aborto=calibrando; detener();}
  }
}
void emitir(){
  int32_t ms=(int32_t)(fin_fase-millis());
  int segundos=calibrando && ms>0?(ms+999)/1000:0;
  Serial.printf("GPIO34:%.2f,GPIO35:%.2f,umbral34:%.2f,umbral35:%.2f,RELAX:%d,PUNO:%d,ABRIR:%d,MEDIO:%d,LISTO:%d,segundos:%d,estado_EMG:%d,mano_robot:%d,MODO:%d,QC:%d,QA:%d,QM:%d,ABORTO:%d,PULGAR:%d,RP:%d,t_esp_ms:%lu,QP:%d,VP:%d\n",
    ch[0].env,ch[1].env,listo?um[0]:0,listo?um[1]:0,
    calibrando&&fase==RELAX?100:0,calibrando&&fase==PUNO?100:0,
    calibrando&&fase==ABRIR?100:0,
    calibrando&&fase==MEDIO?100:0,listo?100:0,segundos,
    calibrando?0:pred,parada?-1:pose,modo,aciertos[PUNO],aciertos[ABRIR],aciertos[MEDIO],aborto?1:0,
    calibrando&&fase==PULGAR?100:0,calibrando&&fase==PULGAR?repPulgar:0,(unsigned long)millis(),aciertosPulgar,pulgarValido?1:0);
}
void tick1ms(){
  while((int32_t)(micros()-t_muestra)<0){}
  uint32_t ahora=micros();
  if((int32_t)(ahora-t_muestra)>=1000) t_muestra=ahora;
  t_muestra+=1000;
  for(int c=0;c<2;c++){
    float x=analogReadMilliVolts(PIN_EMG[c])-1650.0f;
    for(int s=0;s<4;s++){
      float y=SOS[s][0]*x+ch[c].z[s][0];
      ch[c].z[s][0]=SOS[s][1]*x-SOS[s][3]*y+ch[c].z[s][1];
      ch[c].z[s][1]=SOS[s][2]*x-SOS[s][4]*y; x=y;
    }
    ch[c].env+=0.01f*(fabsf(x)-ch[c].env);
  }
  boton();
  if(calibrando && Serial.available()){
    char c=Serial.read(); if(c=='x'||c=='X'){aborto=true; detener();}
  }
  if(++imp>=40){imp=0; emitir();} // 25 Hz para no saturar 115200 baud
}
bool faseMedir(int f,int ms,int descarte,float *media,float *sd){
  fase=f; fin_fase=millis()+ms;
  indicadoresLED(f);
  double suma[2]={0,0}, suma2[2]={0,0}; int n=0;
  for(int i=0;i<ms;i++){
    tick1ms(); if(aborto) return false;
    if(i>=descarte && i%10==0 && media){
      for(int c=0;c<2;c++){float v=ch[c].env; suma[c]+=v; suma2[c]+=(double)v*v;} n++;
    }
  }
  if(media && n) for(int c=0;c<2;c++){
    media[c]=suma[c]/n;
    if(sd) sd[c]=sqrt(fmax(0.0,suma2[c]/n-(double)media[c]*media[c]));
  }
  return true;
}
float distancia(const float *a,const float *b){
  float x=(a[0]-b[0])/escala[0], y=(a[1]-b[1])/escala[1];
  return sqrtf(x*x+y*y);
}
void ajustar(){
  for(int c=0;c<2;c++){
    centro[RELAX][c]=base[c]; escala[c]=fmaxf(1.0f,3*ruido[c]);
    for(int g=1;g<=MEDIO;g++){
      centro[g][c]=0;
      for(int r=0;r<REP;r++) centro[g][c]+=muestras[g][r][c]/REP;
      escala[c]=fmaxf(escala[c],fabsf(centro[g][c]-base[c]));
    }
  }
  for(int g=1;g<=MEDIO;g++){
    float dispersion=0;
    for(int r=0;r<REP;r++) dispersion=fmaxf(dispersion,distancia(muestras[g][r],centro[g]));
    radio[g]=fminf(0.55f,fmaxf(0.18f,1.5f*dispersion+0.08f));
    aciertos[g]=0;
    // Chequeo interno: dejar fuera una repeticion completa del gesto evaluado.
    for(int r=0;r<REP;r++){
      int ganador=RELAX; float mejor=distancia(muestras[g][r],base);
      for(int h=1;h<=MEDIO;h++){
        float p[2]; for(int c=0;c<2;c++) p[c]=(h==g)?(REP*centro[h][c]-muestras[h][r][c])/(REP-1):centro[h][c];
        float d=distancia(muestras[g][r],p); if(d<mejor){mejor=d; ganador=h;}
      }
      if(ganador==g) aciertos[g]++;
    }
  }
  float sel[2]; for(int c=0;c<2;c++) sel[c]=(centro[PUNO][c]-base[c])/fmaxf(centro[ABRIR][c]-base[c],0.001f);
  ic=ASIGNACION==1?0:ASIGNACION==2?1:(sel[0]>=sel[1]?0:1); io=1-ic;
  um[ic]=base[ic]+fmaxf(FRAC_CIERRE*(centro[PUNO][ic]-base[ic]),fmaxf(1.0f,K_REPOSO*ruido[ic]));
  um[io]=base[io]+fmaxf(FRAC_APERTURA*(centro[ABRIR][io]-base[io]),fmaxf(1.0f,K_REPOSO*ruido[io]));
}
// Candidato pulgar: exige activacion y separacion clara frente a los gestos originales.
bool coincidePulgar(const float *v,const float *p,float radioP){
  bool activo=false;
  for(int c=0;c<2;c++) if(fabsf(v[c]-base[c])>fmaxf(0.5f,K_REPOSO*ruido[c])) activo=true;
  float dp=distancia(v,p);
  float otro=distancia(v,base);
  for(int g=1;g<=MEDIO;g++) otro=fminf(otro,distancia(v,centro[g]));
  return activo && dp<=radioP && otro-dp>=0.08f && dp<=0.8f*otro;
}
void ajustarPulgar(){
  for(int c=0;c<2;c++){
    centroPulgar[c]=0;
    for(int r=0;r<REP;r++) centroPulgar[c]+=muestrasPulgar[r][c]/REP;
  }
  float dispersion=0;
  for(int r=0;r<REP;r++) dispersion=fmaxf(dispersion,distancia(muestrasPulgar[r],centroPulgar));
  radioPulgar=fminf(0.55f,fmaxf(0.18f,1.5f*dispersion+0.08f));
  aciertosPulgar=0;
  for(int r=0;r<REP;r++){
    float p[2];
    for(int c=0;c<2;c++) p[c]=(REP*centroPulgar[c]-muestrasPulgar[r][c])/(REP-1);
    // Radio de las otras dos repeticiones, sin usar la repeticion evaluada.
    float d=0;
    for(int j=0;j<REP;j++) if(j!=r) d=fmaxf(d,distancia(muestrasPulgar[j],p));
    float rad=fminf(0.55f,fmaxf(0.18f,1.5f*d+0.08f));
    if(coincidePulgar(muestrasPulgar[r],p,rad)) aciertosPulgar++;
  }
  pulgarValido=aciertosPulgar>=2 && coincidePulgar(centroPulgar,centroPulgar,radioPulgar);
  // No habilitar si una muestra original seria confundida con pulgar.
  for(int g=1;g<=MEDIO;g++) for(int r=0;r<REP;r++)
    if(coincidePulgar(muestras[g][r],centroPulgar,radioPulgar)) pulgarValido=false;
}
void calibrar(){
  detener(); listo=false; calibrando=true; aborto=false; pred=RELAX; modo=4;
  aciertosPulgar=0; pulgarValido=false;
  for(int g=1;g<=MEDIO;g++) aciertos[g]=0;
  bool ok=faseMedir(RELAX,7000,2000,base,ruido);
  for(int r=0;r<REP && ok;r++) for(int g=1;g<=MEDIO && ok;g++){
    ok=faseMedir(RELAX,3000,0,NULL,NULL) && faseMedir(g,3000,500,muestras[g][r],NULL) && faseMedir(RELAX,2500,0,NULL,NULL);
  }
  // Fase adicional: tres repeticiones del pulgar, sin tocar muestras ni umbrales originales.
  for(int r=0;r<REP && ok;r++){
    repPulgar=r+1;
    ok=faseMedir(RELAX,3000,0,NULL,NULL) && faseMedir(PULGAR,3000,500,muestrasPulgar[r],NULL) && faseMedir(RELAX,2500,0,NULL,NULL);
  }
  repPulgar=0;
  if(ok){ajustar(); ajustarPulgar(); listo=true;} else aborto=true;
  calibrando=false;
  indicadoresLED(-1,ok); // Todos encendidos al completar; apagados si se cancela.
  emitir();
}
// Detector de puno y apertura del modo 2, sin cambios.
int clasificar2(const float *v){
    bool c=v[ic]>um[ic], o=v[io]>um[io];
    if(c&&o){
      float nc=(v[ic]-base[ic])/fmaxf(centro[PUNO][ic]-base[ic],um[ic]-base[ic]);
      float no=(v[io]-base[io])/fmaxf(centro[ABRIR][io]-base[io],um[io]-base[io]);
      c=nc>no+0.05f; o=no>nc+0.05f;
      if(!c&&!o) return DUDOSO;
    }
    return c?PUNO:o?ABRIR:RELAX;
}
// Solo el dedo medio utiliza la comparacion con los patrones calibrados.
int clasificarOriginal(){
  float v[2]={ch[0].env,ch[1].env};
  if((modo==3 || modo==4) && aciertos[MEDIO]>=2){
    // Prioridad al puno claro sin cambiar los umbrales del modo 2.
    // Solo se aplica si el canal de cierre distingue puno de medio.
    float fuerzaPuno=centro[PUNO][ic]-base[ic];
    float margen=fmaxf(1.0f,2.0f*ruido[ic]);
    if(clasificar2(v)==PUNO && fuerzaPuno>0 &&
       centro[PUNO][ic]>centro[MEDIO][ic]+margen &&
       v[ic]>=fmaxf(base[ic]+0.60f*fuerzaPuno,centro[MEDIO][ic]+margen)){
      return PUNO;
    }
    bool activo=false;
    for(int c=0;c<2;c++) if(fabsf(v[c]-base[c])>fmaxf(0.5f,K_REPOSO*ruido[c])) activo=true;
    float dm=distancia(v,centro[MEDIO]);
    float otro=fminf(distancia(v,base),fminf(distancia(v,centro[PUNO]),distancia(v,centro[ABRIR])));
    if(activo && dm<=radio[MEDIO] && otro-dm>=0.08f && dm<=0.8f*otro) return MEDIO;
  }
  return clasificar2(v);
}
int clasificar(){
  if(modo==4 && pulgarValido){
    float v[2]={ch[0].env,ch[1].env};
    if(coincidePulgar(v,centroPulgar,radioPulgar)) return PULGAR;
  }
  return clasificarOriginal();
}
void setup(){
  Serial.begin(115200); pinMode(PIN_BOTON,INPUT_PULLUP); analogReadResolution(12);
  for(int c=0;c<2;c++) analogSetPinAttenuation(PIN_EMG[c],ADC_11db);
  for(int i=0;i<4;i++) ESP32PWM::allocateTimer(i);
  for(int i=0;i<5;i++){pinMode(PIN_LEDS[i],OUTPUT); digitalWrite(PIN_LEDS[i],LOW);}
  inicioEspera=millis();
  t_muestra=micros(); // Mantiene el muestreo durante los 10 s de preparacion.
}
void loop(){
  tick1ms(); if(++ciclo<10) return; ciclo=0;
  if(Serial.available()){
    char k=Serial.read();
    if(k=='c'||k=='C'){inicioAutomatico=false; calibrar(); return;}
    if(k=='x'||k=='X'){inicioAutomatico=false; detener();}
    if(k=='2'||k=='3'||k=='4'){detener(); modo=k-'0';}
    if((k=='a'||k=='A')&&parada) habilitar();
  }
  if(inicioAutomatico && millis()-inicioEspera>=ESPERA_INICIAL_MS){
    inicioAutomatico=false;
    calibrar();
    if(listo && !aborto) habilitar(); // Sustituye el comando A de Python.
    return;
  }
  if(!listo) return;
  pred=clasificar();
  if(parada) return;
  mover();
  if(pred==RELAX){if(reposoCuenta<20) reposoCuenta++; if(reposoCuenta>=20) armado=true;}
  else reposoCuenta=0;
  if(pred!=candidato){candidato=pred; cuenta=0;}
  if(cuenta<100) cuenta++;
  int tiempo=(pred==MEDIO||pred==PULGAR)?20:(pred==PUNO?10:12);
  if(pred>=PUNO&&pred<=PULGAR && cuenta>=tiempo && millis()-ultimoCambio>=350){
    if(pose!=pred){pose=pred; ultimoCambio=millis();}
    cuenta=0;
  }
}
