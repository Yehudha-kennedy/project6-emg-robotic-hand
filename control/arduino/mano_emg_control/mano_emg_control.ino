// mano_emg_control.ino - Control EMG completo de la mano robotica (Proyecto 6): ESP32 + dos AD8232 + 5 servos.
//
// Toda la logica esta en control_emg.h (la misma que se prueba en la PC con control/pruebas):
//   filtro 65-150 Hz + notch 60/120 Hz -> envolvente RMS de 100 ms -> linea base y MVC -> umbral adaptativo
//   -> modo DOS CANALES (puno cierra, abrir abre, cocontraccion no mueve) o modo PROPORCIONAL (un canal)
//   -> timeout de 15 s de actividad continua -> parada segura.
//
// Libreria necesaria: ESP32Servo (Arduino IDE -> Herramientas -> Gestionar bibliotecas -> "ESP32Servo").
// Deja control_emg.h en la MISMA carpeta que este archivo.
//
// Conexion (igual que mano_abrir_cerrar.ino):
//   AD8232 flexores:   OUTPUT -> GPIO34 | LO+ -> GPIO32 | LO- -> GPIO33 (LO opcionales)
//   AD8232 extensores: OUTPUT -> GPIO35 | LO+ -> GPIO25 | LO- -> GPIO26 (LO opcionales)
//   Los dos: 3.3V -> 3V3 | GND -> GND | SDN sin conectar
//   Servos (senal): pulgar GPIO23 | indice GPIO22 | medio GPIO21 | anular GPIO19 | menique GPIO18
//   Servos rojo (+) -> BATERIA 5-6 V (2-3 A) con condensador de 470-1000 uF | negativo -> GND comun con el ESP32.
//   NUNCA alimentes los servos desde el ESP32. Laptop sin cargador mientras haya electrodos puestos.
//
// Uso (Monitor Serie a 115200 baudios):
//   1) Al encender calibra: 7 s relajado, 3 punos y 3 aperturas lo mas fuerte que puedas (3 s cada uno).
//      Si la calibracion no sirve, la mano no arranca y lo dice: revisa los electrodos y envia 'c'.
//   2) Ordenes por el Monitor Serie: c = recalibrar | m = cambiar de modo | s = parada | r = reanudar |
//      p = ver la calibracion | g = encender/apagar las lineas para el Serial Plotter.
//   3) Boton BOOT: parada segura (abre la mano y suelta los servos). Pulsalo otra vez para reanudar.
//      Es una parada por software: NO corta la alimentacion de los servos. Pon un interruptor en su bateria.
//   4) Serial Plotter (cierra antes el Monitor): act_flex, act_ext, umbral_cierre, umbral_apertura y cierre
//      en % de la MVC, y estado x 10 (1 reposo, 2 cerrando, 3 abriendo, 4 cocontraccion, 5 actividad,
//      6 timeout, 7 parada).

#include <ESP32Servo.h>
#include "control_emg.h"

// =============================== Configuracion ===============================
const int PIN_EMG[2] = {34, 35};          // OUTPUT de los dos AD8232 (flexores, extensores)
const int PIN_LOP[2] = {32, 25};          // LO+ de cada modulo (electrodo suelto)
const int PIN_LOM[2] = {33, 26};          // LO- de cada modulo
const int PIN_BOTON  = 0;                 // BOOT/GPIO0 opcional para parar; la calibracion inicia automaticamente
const int N_SERVOS = 5;
const int PIN_SERVO[N_SERVOS]   = {23, 22, 21, 19, 18};       // pulgar, indice, medio, anular, menique
const int ANG_ABIERTO[N_SERVOS] = {30, 30, 30, 30, 30};       // angulo de cada dedo estirado (ajustalo a tu mano)
const int ANG_CERRADO[N_SERVOS] = {150, 150, 150, 150, 150};  // angulo de cada dedo doblado (evita 0 y 180)
const emg::Modo MODO_INICIAL = emg::DOS_CANALES;              // o emg::PROPORCIONAL
const int N_REPETICIONES = 3;             // punos y aperturas de calibracion

void imprimir_calibracion();
void reanudar();

// =============================== Variables ===============================
emg::Control ctl;
Servo servos[N_SERVOS];
int ultimo_ang[N_SERVOS];
bool servos_conectados = false, graficar = true;
uint32_t t_muestra = 0;
int dedo_rr = 0, ciclo = 0, ciclo_imp = 0;
uint8_t estado_anterior = 255;
static float buf0[500], buf1[500], tmp[500];          // arreglos de calibracion (globales: no caben en la pila)

// =============================== Muestreo ===============================
// Toma una muestra de cada sensor cada 1 ms. Devuelve cuanto se atraso (ms) el muestreo.
uint32_t muestrear() {
  uint32_t atraso = 0;
  int32_t falta = (int32_t)(t_muestra - micros());
  if (falta > 0) delayMicroseconds(falta);
  else if (falta < -1000) {                            // atrasado mas de 1 ms: reengancha sin intentar recuperar
    atraso = (uint32_t)(-falta) / 1000;
    t_muestra = micros();
  }
  t_muestra += 1000;
  ctl.muestra((float)analogReadMilliVolts(PIN_EMG[0]), (float)analogReadMilliVolts(PIN_EMG[1]));
  return atraso;
}

bool electrodo_suelto() {
  for (int c = 0; c < 2; c++) if (digitalRead(PIN_LOP[c]) || digitalRead(PIN_LOM[c])) return true;
  return false;
}

// Espera ms milisegundos muestreando y guarda la envolvente de cada sensor cada 10 ms (si e0 y e1 no son nulos)
int esperar_guardando(int ms, float *e0, float *e1, int max_n) {
  int n = 0;
  for (int i = 0; i < ms; i++) {
    muestrear();
    if (i % 10 == 9) {
      ctl.paso(false, 0);                              // en calibracion solo actualiza las envolventes
      if (e0 && n < max_n) { e0[n] = ctl.env[0]; e1[n] = ctl.env[1]; n++; }
    }
  }
  return n;
}

void esperar(int ms) { esperar_guardando(ms, nullptr, nullptr, 0); }

// =============================== Servos ===============================
int angulo(int i) { return ANG_ABIERTO[i] + (int)lroundf(ctl.cierre * (ANG_CERRADO[i] - ANG_ABIERTO[i])); }

void conectar_servos() {
  if (servos_conectados) return;
  for (int i = 0; i < N_SERVOS; i++) {
    servos[i].setPeriodHertz(50);
    servos[i].attach(PIN_SERVO[i], 500, 2400);
    ultimo_ang[i] = -1;                                // obliga a enviar el angulo
  }
  servos_conectados = true;
}

void soltar_servos() {
  if (!servos_conectados) return;
  for (int i = 0; i < N_SERVOS; i++) servos[i].detach();
  servos_conectados = false;
}

void mover_un_dedo() {                                 // un dedo cada 10 ms: reparte el pico de corriente
  if (!servos_conectados) return;
  for (int k = 0; k < N_SERVOS; k++) {
    int i = (dedo_rr + k) % N_SERVOS, a = angulo(i);
    bool extremo = (a == ANG_ABIERTO[i] || a == ANG_CERRADO[i]);
    if (ultimo_ang[i] < 0 || abs(a - ultimo_ang[i]) >= 2 || (extremo && a != ultimo_ang[i])) {
      servos[i].write(a); ultimo_ang[i] = a; dedo_rr = (i + 1) % N_SERVOS; return;
    }
  }
}

// =============================== Calibracion ===============================
float contraccion(const char *orden, int canal_mvc, float nivel[2]) {
  Serial.printf("\n%s\n", orden);
  for (int s = 3; s >= 1; s--) { Serial.printf("   %d...\n", s); esperar(1000); }
  Serial.println("   >>> YA, FUERTE (3 s) <<<");
  esperar(500);                                        // tiempo de reaccion
  int n = esperar_guardando(2500, buf0, buf1, 250);              // meseta: 0.5 a 3 s
  nivel[0] = emg::nivel_contraccion(buf0, n, tmp);     // percentil 90 de la envolvente
  nivel[1] = emg::nivel_contraccion(buf1, n, tmp);
  Serial.println("   Relaja.");
  esperar(3000);
  return nivel[canal_mvc];
}

void calibrar() {
  ctl.estado = emg::CALIBRANDO;
  ctl.fijar_cierre(0);
  conectar_servos();
  for (int i = 0; i < N_SERVOS * 2; i++) { mover_un_dedo(); esperar(10); }
  Serial.println("\n=== CALIBRACION === Brazo apoyado y mano relajada (7 s)...");
  esperar(2000);                                       // deja que se asienten filtro y ventana
  int n = esperar_guardando(5000, buf0, buf1, 500);
  float base[2], sd[2], puno[2] = {0, 0}, abre[2] = {0, 0}, x[2];
  emg::estadisticas_reposo(buf0, n, tmp, base[0], sd[0]);
  emg::estadisticas_reposo(buf1, n, tmp, base[1], sd[1]);
  for (int r = 0; r < N_REPETICIONES; r++) {
    contraccion("CIERRA EL PUNO lo mas fuerte que puedas.", 0, x);
    for (int c = 0; c < 2; c++) puno[c] += x[c] / N_REPETICIONES;
    contraccion("ABRE Y ESTIRA LOS DEDOS lo mas fuerte que puedas.", 1, x);
    for (int c = 0; c < 2; c++) abre[c] += x[c] / N_REPETICIONES;
  }
  ctl.calibrar(base, sd, puno, abre);
  imprimir_calibracion();
}

void imprimir_calibracion() {
  const emg::Calibracion &k = ctl.cal;
  Serial.println("\n=== CALIBRACION: RESULTADO ===");
  for (int c = 0; c < 2; c++)
    Serial.printf("Sensor %d (GPIO%d): reposo %.1f +/- %.1f mV | puno %.1f | abrir %.1f\n", c + 1, PIN_EMG[c], k.base[c], k.sd[c], k.puno[c], k.abre[c]);
  Serial.printf("Cierra: sensor %d (GPIO%d) | abre: sensor %d (GPIO%d)\n", k.ic + 1, PIN_EMG[k.ic], k.io + 1, PIN_EMG[k.io]);
  Serial.printf("Umbrales (%% de la MVC): actividad flexor %.0f, extensor %.0f | cierre %.0f | apertura %.0f\n",
                ctl.on_f * 100, ctl.on_e * 100, ctl.uc * 100, ctl.uo * 100);
  Serial.printf("Envolvente: %s de %d ms | modo: %s\n", ctl.cfg.usar_rms ? "RMS" : "MAV", ctl.cfg.ventana_ms,
                ctl.modo == emg::DOS_CANALES ? "dos canales (abrir/cerrar)" : "proporcional (un canal)");
  if (k.valida) Serial.println("Calibracion valida. Listo.\n");
  else Serial.printf("CALIBRACION NO VALIDA: %s. La mano no se movera. Revisa los electrodos y envia 'c'.\n\n", k.problema);
}

// =============================== Ordenes ===============================
void leer_boton() {
  static int previo = HIGH; static uint32_t t_cambio = 0;
  int ahora = digitalRead(PIN_BOTON);
  if (ahora != previo && millis() - t_cambio > 50) {
    t_cambio = millis(); previo = ahora;
    if (ahora == LOW) {
      if (ctl.estado != emg::PARADA) ctl.parar(emg::BOTON);
      else reanudar();
    }
  }
}

void reanudar() {
  if (ctl.reanudar(electrodo_suelto())) { conectar_servos(); Serial.println("REANUDADO: relaja la mano antes de la primera orden."); }
  else Serial.printf("No se puede reanudar (%s). Revisa electrodos y senal, o recalibra con 'c'.\n", ctl.cal.valida ? "electrodo suelto o senal en el tope" : ctl.cal.problema);
}

void leer_serie() {
  if (!Serial.available()) return;
  char ch = Serial.read();
  if (ch == 'c' || ch == 'C') calibrar();
  else if (ch == 'm' || ch == 'M') {
    ctl.cambiar_modo(ctl.modo == emg::DOS_CANALES ? emg::PROPORCIONAL : emg::DOS_CANALES);
    Serial.printf("Modo: %s\n", ctl.modo == emg::DOS_CANALES ? "dos canales (abrir/cerrar)" : "proporcional (un canal)");
  }
  else if (ch == 's' || ch == 'S') ctl.parar(emg::ORDEN_SERIE);
  else if (ch == 'r' || ch == 'R') reanudar();
  else if (ch == 'p' || ch == 'P') imprimir_calibracion();
  else if (ch == 'g' || ch == 'G') graficar = !graficar;
}

void graficar_linea() {
  Serial.printf("act_flex:%.0f,act_ext:%.0f,umbral_cierre:%.0f,umbral_apertura:%.0f,cierre:%.0f,estado:%d\n",
                ctl.af * 100, ctl.ae * 100, ctl.uc * 100, ctl.uo * 100, ctl.cierre * 100, (int)ctl.estado * 10);
}

// =============================== Programa ===============================
void setup() {
  Serial.begin(115200);
  for (int c = 0; c < 2; c++) { pinMode(PIN_LOP[c], INPUT_PULLDOWN); pinMode(PIN_LOM[c], INPUT_PULLDOWN); }
  pinMode(PIN_BOTON, INPUT_PULLUP);
  analogReadResolution(12);
  for (int c = 0; c < 2; c++) analogSetPinAttenuation(PIN_EMG[c], ADC_11db);
  ESP32PWM::allocateTimer(0); ESP32PWM::allocateTimer(1); ESP32PWM::allocateTimer(2); ESP32PWM::allocateTimer(3);
  ctl.modo = MODO_INICIAL;
  ctl.iniciar((float)analogReadMilliVolts(PIN_EMG[0]), (float)analogReadMilliVolts(PIN_EMG[1]));
  delay(1000);
  t_muestra = micros();
  calibrar();
}

void loop() {
  uint32_t atraso = muestrear();
  static uint32_t atraso_max = 0;
  if (atraso > atraso_max) atraso_max = atraso;
  if (++ciclo < 10) return;                            // el control decide cada 10 ms
  ciclo = 0;
  leer_serie();
  leer_boton();
  ctl.paso(electrodo_suelto(), atraso_max);
  atraso_max = 0;
  if (ctl.servos_sueltos) soltar_servos(); else mover_un_dedo();
  if (ctl.estado != estado_anterior) {                 // avisa los cambios importantes de estado
    if (ctl.estado == emg::PARADA) Serial.printf("PARADA SEGURA: %s. Pulsa BOOT o envia 'r' para reanudar.\n", emg::nombre_motivo(ctl.motivo));
    else if (ctl.estado == emg::TIEMPO_LIMITE) Serial.println("TIEMPO_LIMITE: 15 s de actividad continua. La mano queda quieta hasta que relajes 1 s.");
    estado_anterior = ctl.estado;
  }
  if (graficar && ++ciclo_imp >= 2) { ciclo_imp = 0; graficar_linea(); }   // 50 lineas por segundo
}
