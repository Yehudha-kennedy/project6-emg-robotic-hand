// mano_abrir_cerrar.ino - La mano robot se CIERRA con el puno y se ABRE al abrir la mano (los 5 dedos a la vez)
// ESP32 + dos AD8232 + 5 servos. Despues, con el modelo de IA, se podra mover cada dedo por separado.
//
// Libreria necesaria: ESP32Servo (Arduino IDE -> Herramientas -> Gestionar bibliotecas -> "ESP32Servo")
//
// Conexion:
//   AD8232 sensor 1: OUTPUT -> GPIO34 | LO+ -> GPIO32 | LO- -> GPIO33 (LO opcionales)
//   AD8232 sensor 2: OUTPUT -> GPIO35 | LO+ -> GPIO25 | LO- -> GPIO26 (LO opcionales)
//   Los dos: 3.3V -> 3V3 | GND -> GND | SDN sin conectar
//   Servos (cable de senal): pulgar GPIO23 (naranja) | indice GPIO22 (verde) | medio GPIO21 (cafe) |
//                            anular GPIO19 (blanco) | menique GPIO18 (azul)
//   Servos rojo (+) -> BATERIA 5-6 V (que aguante 2-3 A) con un condensador de 470-1000 uF | cafe (-) -> GND comun con el ESP32
//   NUNCA alimentes los servos desde el ESP32. Laptop sin cargador mientras tengas electrodos puestos.
//
// Uso:
//   1) Al encender calibra (Monitor Serie a 115200 baudios): relajas 7 s, cierras el puno 2 veces y abres la mano
//      2 veces cuando lo pida. El programa decide solo que sensor "ve" el puno y cual la apertura, asi que da igual
//      si los cables o los electrodos quedaron cruzados.
//   2) Puno -> la mano se cierra. Abrir y estirar los dedos -> la mano se abre. Relajado -> se queda como esta.
//   3) Envia 'c' por el Monitor Serie para recalibrar. Boton BOOT = parada (suelta los servos); otra vez para seguir.
//   4) Serial Plotter (cierra antes el Monitor): puno, umbral_puno, abrir, umbral_abrir, mano (alto = cerrada).
// Senal: filtro digital 65-150 Hz + notch 60 y 120 Hz, rectificado y suavizado de 0.1 s. Con tu grabacion del 24 nov
// (simulacion offline): la mano termino cerrada tras 6/6 punos y abierta tras 6/6 aperturas.

#include <ESP32Servo.h>

// =============================== Configuracion ===============================
const int PIN_EMG[2] = {34, 35};          // OUTPUT de los dos AD8232
const int PIN_LOP[2] = {32, 25};          // LO+ de cada modulo (electrodo suelto)
const int PIN_LOM[2] = {33, 26};          // LO- de cada modulo
const int PIN_BOTON  = 0;                 // boton BOOT: parada

const int N_SERVOS = 5;
const int PIN_SERVO[N_SERVOS]   = {23, 22, 21, 19, 18};       // pulgar, indice, medio, anular, menique (tu nota)
const int ANG_ABIERTO[N_SERVOS] = {30, 30, 30, 30, 30};       // angulo de cada dedo estirado (ajustalo a tu mano)
const int ANG_CERRADO[N_SERVOS] = {150, 150, 150, 150, 150};  // angulo de cada dedo doblado
// Si un dedo se mueve al reves, intercambia sus dos valores. Evita 0 y 180: en los topes el servo zumba.

const int   ASIGNACION    = 0;            // 0 = automatica | 1 = el sensor 1 (GPIO34) cierra | 2 = el sensor 2 (GPIO35) cierra
const float FRAC_CIERRE   = 0.5f;         // umbral del puno: a mitad entre "abrir" y "puno" en el sensor del puno
const float FRAC_APERTURA = 0.6f;         // umbral de apertura: 60 % de la actividad de "abrir" en el otro sensor
const float K_REPOSO      = 4.0f;         // y nunca menos que reposo + 4 desviaciones estandar
const int   DEB_CIERRE    = 10;           // el puno debe durar 10 x 10 ms = 0.1 s para cerrar
const int   DEB_APERTURA  = 25;           // la apertura debe durar 0.25 s para abrir
const int   REFRACTARIO   = 100;          // tras un puno, 1 s sin aceptar "abrir" (al relajar se activa el otro sensor)
// Si la mano se abre sola: sube FRAC_APERTURA. Si el puno no la cierra: baja FRAC_CIERRE (y recalibra con 'c').

// Filtro digital (fs = 1000 Hz): pasa banda 65-150 Hz (2 secciones) + notch 60 Hz + notch 120 Hz. {b0, b1, b2, a1, a2}
const float SOS[4][5] = {
  {0.051199793f,  0.102399586f, 0.051199793f, -1.061389644f, 0.619519613f},
  {1.000000000f, -2.000000000f, 1.000000000f, -1.581030677f, 0.759694979f},
  {0.963653884f, -1.791965444f, 0.963653884f, -1.791965444f, 0.927307768f},
  {0.963653884f, -1.404946898f, 0.963653884f, -1.404946898f, 0.927307768f},
};

// =============================== Variables ===============================
struct Canal { float z[4][2]; float env; };
Canal ch[2];
float rep_m[2], rep_sd[2], nivel_puno[2], nivel_abre[2];
int ic = 1, io = 0;                       // indice del sensor que cierra (ic) y del que abre (io)
float u_c = 1e9, u_o = 1e9;               // umbrales en mV de envolvente
Servo servos[N_SERVOS];
int ultimo_ang[N_SERVOS];
bool mano_cerrada = false, parada = false, servos_conectados = false;
int cnt_c = 0, cnt_o = 0, ciclo = 0, ciclo_imp = 0;
uint32_t t_muestra, tick = 0, tick_cierre = 0, t_suelto = 0;

// =============================== Senal ===============================
float filtrar(Canal &c, float x) {                  // 4 biquads en forma directa II transpuesta
  for (int s = 0; s < 4; s++) {
    float y = SOS[s][0] * x + c.z[s][0];
    c.z[s][0] = SOS[s][1] * x - SOS[s][3] * y + c.z[s][1];
    c.z[s][1] = SOS[s][2] * x - SOS[s][4] * y;
    x = y;
  }
  return x;
}

void tick_1ms() {                                   // una muestra de cada sensor cada 1 ms
  while ((int32_t)(micros() - t_muestra) < 0) {}
  t_muestra += 1000;
  for (int i = 0; i < 2; i++) {
    float y = filtrar(ch[i], (float)analogReadMilliVolts(PIN_EMG[i]) - 1650.0f);
    ch[i].env += (fabsf(y) - ch[i].env) * 0.01f;   // rectifica y suaviza (unos 0.1 s)
  }
}

void esperar(int ms) { for (int i = 0; i < ms; i++) tick_1ms(); }

void medir(float *media, float *desv, int ms) {     // media (y DE) de cada envolvente, tomada cada 10 ms
  double s[2] = {0, 0}, s2[2] = {0, 0};
  int n = 0;
  for (int i = 0; i < ms; i++) {
    tick_1ms();
    if (i % 10 == 0) {
      for (int c = 0; c < 2; c++) { s[c] += ch[c].env; s2[c] += (double)ch[c].env * ch[c].env; }
      n++;
    }
  }
  for (int c = 0; c < 2; c++) {
    media[c] = s[c] / n;
    if (desv) desv[c] = sqrt(fmax(s2[c] / n - (s[c] / n) * (s[c] / n), 0.0));
  }
}

// =============================== Servos ===============================
int angulo(int i) { return mano_cerrada ? ANG_CERRADO[i] : ANG_ABIERTO[i]; }

void mover_un_dedo() {                              // un dedo por ciclo de 10 ms: reparte el pico de corriente
  if (!servos_conectados) return;
  for (int i = 0; i < N_SERVOS; i++) {
    if (angulo(i) != ultimo_ang[i]) { servos[i].write(angulo(i)); ultimo_ang[i] = angulo(i); return; }
  }
}

void mover_todos() {                                // todos los dedos, uno cada 40 ms (sin dejar de muestrear)
  for (int i = 0; i < N_SERVOS; i++) { mover_un_dedo(); esperar(40); }
}

void conectar_servos() {
  for (int i = 0; i < N_SERVOS; i++) {
    servos[i].setPeriodHertz(50);
    servos[i].attach(PIN_SERVO[i], 500, 2400);
    ultimo_ang[i] = -1;                             // obliga a enviar el angulo
  }
  servos_conectados = true;
  mover_todos();
}

// =============================== Calibracion ===============================
void movimiento(const char *orden, float *acum) {
  Serial.printf("\n%s\n", orden);
  for (int s = 3; s >= 1; s--) { Serial.printf("   %d...\n", s); esperar(1000); }
  Serial.println("   >>> YA, FUERTE (3 s) <<<");
  esperar(500);                                     // deja pasar el tiempo de reaccion
  float m[2];
  medir(m, NULL, 2500);
  for (int c = 0; c < 2; c++) acum[c] += m[c] / 2;  // promedio de las 2 repeticiones
  Serial.println("   Relaja.");
  esperar(2500);
}

void calibrar() {
  mano_cerrada = false; mover_todos();
  Serial.println("\n=== CALIBRACION === Brazo apoyado y mano relajada (7 s)...");
  esperar(2000);                                    // deja que se asienten los filtros
  medir(rep_m, rep_sd, 5000);
  for (int c = 0; c < 2; c++) { nivel_puno[c] = 0; nivel_abre[c] = 0; }
  for (int r = 1; r <= 2; r++) {
    movimiento("CIERRA EL PUNO lo mas fuerte que puedas.", nivel_puno);
    movimiento("ABRE Y ESTIRA LOS DEDOS lo mas fuerte que puedas.", nivel_abre);
  }
  float sel[2];                                     // cuanto mas responde cada sensor al puno que a la apertura
  for (int c = 0; c < 2; c++) sel[c] = (nivel_puno[c] - rep_m[c]) / fmaxf(nivel_abre[c] - rep_m[c], 0.001f);
  if (ASIGNACION == 1) ic = 0;
  else if (ASIGNACION == 2) ic = 1;
  else ic = (sel[0] >= sel[1]) ? 0 : 1;
  io = 1 - ic;
  u_c = fmaxf(nivel_abre[ic] + FRAC_CIERRE * (nivel_puno[ic] - nivel_abre[ic]), rep_m[ic] + K_REPOSO * rep_sd[ic]);
  u_o = fmaxf(rep_m[io] + FRAC_APERTURA * (nivel_abre[io] - rep_m[io]), rep_m[io] + K_REPOSO * rep_sd[io]);

  Serial.println("\n=== RESULTADO ===");
  for (int c = 0; c < 2; c++)
    Serial.printf("Sensor %d (GPIO%d): reposo %.1f +/- %.1f | puno %.1f | abrir %.1f\n",
                  c + 1, PIN_EMG[c], rep_m[c], rep_sd[c], nivel_puno[c], nivel_abre[c]);
  Serial.printf("CIERRA la mano: sensor %d (GPIO%d), umbral %.1f\n", ic + 1, PIN_EMG[ic], u_c);
  Serial.printf("ABRE la mano:   sensor %d (GPIO%d), umbral %.1f\n", io + 1, PIN_EMG[io], u_o);
  if (nivel_puno[ic] < rep_m[ic] + 5 * rep_sd[ic])
    Serial.println("OJO: el puno casi no se distingue del reposo. Revisa los electrodos y envia 'c'.");
  if (nivel_puno[ic] < 1.3f * nivel_abre[ic])
    Serial.println("OJO: en el sensor del puno, cerrar y abrir se parecen. Puede confundirse; recalibra con 'c'.");
  if (nivel_abre[io] < rep_m[io] + 5 * rep_sd[io])
    Serial.println("OJO: al abrir casi no sube el otro sensor. Revisa sus electrodos y envia 'c'.");
  Serial.println("Listo. Cierra el Monitor y abre el Serial Plotter si quieres ver las senales.\n");
  cnt_c = cnt_o = 0;
  tick_cierre = tick;
}

// =============================== Control ===============================
void leer_boton() {                                 // BOOT: parada / seguir
  static int previo = HIGH;
  static uint32_t t_cambio = 0;
  int ahora = digitalRead(PIN_BOTON);
  if (ahora != previo && millis() - t_cambio > 50) {
    t_cambio = millis();
    previo = ahora;
    if (ahora == LOW) {
      parada = !parada;
      if (parada) {
        for (int i = 0; i < N_SERVOS; i++) servos[i].detach();
        servos_conectados = false;
        Serial.println("PARADA");
      } else {
        conectar_servos();
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  analogReadResolution(12);
  for (int c = 0; c < 2; c++) {
    pinMode(PIN_LOP[c], INPUT_PULLDOWN);           // si no conectas LO+/LO-, se leen como 0
    pinMode(PIN_LOM[c], INPUT_PULLDOWN);
    analogSetPinAttenuation(PIN_EMG[c], ADC_11db);
    for (int s = 0; s < 4; s++) { ch[c].z[s][0] = 0; ch[c].z[s][1] = 0; }
    ch[c].env = 0;
  }
  ESP32PWM::allocateTimer(0); ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2); ESP32PWM::allocateTimer(3);
  t_muestra = micros();
  conectar_servos();                                // empieza con la mano abierta
  calibrar();
}

void loop() {
  tick_1ms();
  if (++ciclo < 10) return;                         // el control corre cada 10 ms
  ciclo = 0;
  tick++;

  if (Serial.available()) {
    char k = Serial.read();
    if (k == 'c' || k == 'C') { calibrar(); return; }
  }
  leer_boton();

  bool suelto = false;
  for (int c = 0; c < 2; c++) suelto = suelto || digitalRead(PIN_LOP[c]) || digitalRead(PIN_LOM[c]);
  if (suelto) t_suelto = millis();

  float ec = ch[ic].env, eo = ch[io].env;
  bool c_act = ec > u_c, o_act = eo > u_o;
  cnt_c = c_act ? cnt_c + 1 : 0;
  cnt_o = (o_act && !c_act) ? cnt_o + 1 : 0;        // el puno tiene prioridad: tambien activa el otro sensor
  if (c_act) tick_cierre = tick;

  if (!parada) {
    if (t_suelto != 0 && millis() - t_suelto < 2000) {          // electrodo suelto: abre y no obedece
      mano_cerrada = false; cnt_c = cnt_o = 0;
    } else if (cnt_c >= DEB_CIERRE) {
      mano_cerrada = true;
    } else if (cnt_o >= DEB_APERTURA && tick - tick_cierre > (uint32_t)REFRACTARIO) {
      mano_cerrada = false;
    }
    mover_un_dedo();                                // los 5 dedos se mueven en 50 ms, uno tras otro
  }

  if (++ciclo_imp >= 2) {                           // 50 datos por segundo al Serial Plotter
    ciclo_imp = 0;
    Serial.print("puno:");          Serial.print(ec, 1);
    Serial.print(",umbral_puno:");  Serial.print(u_c, 1);
    Serial.print(",abrir:");        Serial.print(eo, 1);
    Serial.print(",umbral_abrir:"); Serial.print(u_o, 1);
    Serial.print(",mano:");         Serial.println(mano_cerrada ? 1.2f * fmaxf(u_c, u_o) : 0.0f, 1);
  }
}
