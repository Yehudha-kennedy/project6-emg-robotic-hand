// control_emg.h - Cadena completa de control EMG de la mano robotica (Proyecto 6).
//
// Es C++ puro, sin Arduino: el mismo archivo corre en el ESP32 (mano_emg_control.ino) y en la PC
// (control/pruebas), donde se prueba con senales sinteticas y con las grabaciones reales.
//
// Cadena (una muestra de cada sensor cada 1 ms, una decision cada 10 ms):
//   1) Filtro digital: pasabanda 65-150 Hz + notch 60 y 120 Hz (4 biquads, fs = 1000 Hz).
//   2) Envolvente: RMS (o MAV) en una ventana deslizante de 100 ms, calculada cada 10 ms.
//   3) Normalizacion: a = (envolvente - linea base de reposo) / (MVC - linea base), por canal.
//   4) Umbral adaptativo: linea base + K_SD desviaciones del reposo, nunca menos de UMBRAL_MIN de la MVC;
//      la linea base y su desviacion se actualizan solas mientras la persona descansa (tau = 20 s).
//   5) Decision con dos canales: cerrar, abrir, reposo o cocontraccion (ambigua -> no mueve), con
//      antirrebote, refractario tras el puno y una orden por contraccion.
//      Modo proporcional (un canal): el cierre sigue la actividad del flexor (apertura proporcional).
//   6) Seguridad: tiempo limite de actividad continua (timeout) y parada segura (boton, orden por serie,
//      electrodo suelto, senal en el tope o plana, retraso del muestreo, calibracion no valida).
#pragma once
#include <math.h>
#include <stdint.h>

namespace emg {

const int FS_HZ = 1000;                 // muestras por segundo de cada sensor
const int PASO_MS = 10;                 // el control decide cada 10 ms (100 Hz)
const int VENTANA_MAX = 300;            // tamano maximo de la ventana de la envolvente (muestras)

struct Config {
  int   ventana_ms      = 100;     // ventana de la envolvente (ms)
  bool  usar_rms        = true;    // true: RMS | false: MAV (valor absoluto medio)
  float k_sd            = 4.0f;    // umbral de actividad = base + 4 desviaciones del reposo...
  float umbral_min      = 0.15f;   // ...pero nunca menos de 15 % de la MVC
  float histeresis      = 0.7f;    // deja de estar activo por debajo de 0.7 x umbral
  float frac_cierre     = 0.5f;    // cerrar: flexor por encima de la mitad entre "abrir" y "puno"
  float frac_apertura   = 0.4f;    // abrir: extensor por encima de 40 % de su MVC
  float margen_dir      = 0.3f;    // zona ambigua (cocontraccion) alrededor del punto medio puno/apertura
  int   deb_cierre_ms   = 100;     // el puno debe durar 0.1 s para cerrar
  int   deb_apertura_ms = 200;     // la apertura debe durar 0.2 s para abrir
  int   refractario_ms  = 1000;    // tras un puno, 1 s sin aceptar "abrir" (rebote al relajar)
  int   reposo_orden_ms = 300;     // una orden por contraccion: repetirla exige 0.3 s de reposo
  float tau_adapt_s     = 20.0f;   // constante de tiempo del umbral adaptativo
  int   reposo_adapt_ms = 1000;    // solo adapta tras 1 s seguido de reposo
  float vel_max         = 2.0f;    // velocidad maxima de la mano (recorrido completo en 0.5 s)
  float act_lleno       = 0.6f;    // modo proporcional: con 60 % de la MVC la mano queda cerrada
  bool  veto_extensor   = true;    // modo proporcional con 2 sensores: el extensor solo veta (apertura o cocontraccion)
  uint32_t t_max_activo_ms   = 15000;  // timeout: 15 s de actividad continua
  uint32_t t_salir_timeout_ms = 1000;  // para salir del timeout hay que relajar 1 s
  uint32_t t_suelto_ms   = 300;    // electrodo suelto durante 0.3 s -> parada segura
  float sat_bajo_mv      = 200.0f; // senal en el tope: por debajo de 200 mV...
  float sat_alto_mv      = 3000.0f;// ...o por encima de 3000 mV (los mismos limites que calidad_grabaciones.py)
  uint32_t t_sat_ms      = 1500;   // parada si la senal queda en el tope 1.5 s (neto; los toques breves no cuentan)
  float sd_plana_mv      = 0.5f;   // parada si la senal cruda casi no varia (sensor apagado o cable cortado)
  uint32_t t_plana_ms    = 2000;
  uint32_t t_watchdog_ms = 50;     // parada si el muestreo se atrasa mas de 50 ms
  uint32_t t_soltar_ms   = 1000;   // en parada: abre la mano y suelta los servos al cabo de 1 s
  float umbral_max_ok    = 0.5f;   // calibracion valida si el umbral de reposo queda por debajo de 50 % de la MVC...
  float sep_min          = 0.3f;   // ...y si puno y apertura dan patrones distintos (distancia en log >= 0.3)
};

// Filtro (fs = 1000 Hz): pasabanda 65-150 Hz (2 secciones) + notch 60 Hz + notch 120 Hz. {b0, b1, b2, a1, a2}
const float SOS[4][5] = {
  {0.051199793f,  0.102399586f, 0.051199793f, -1.061389644f, 0.619519613f},
  {1.000000000f, -2.000000000f, 1.000000000f, -1.581030677f, 0.759694979f},
  {0.963653884f, -1.791965444f, 0.963653884f, -1.791965444f, 0.927307768f},
  {0.963653884f, -1.404946898f, 0.963653884f, -1.404946898f, 0.927307768f},
};

// ----------------------------------------------------------------------------------------------
// Un canal: filtro + envolvente en ventana deslizante + vigilancia de la senal cruda
struct Canal {
  float z[4][2];
  float buf[VENTANA_MAX];
  int   n_ventana = 100, pos = 0, llenas = 0;
  double suma_abs = 0, suma_cuad = 0;
  int   desde_recalculo = 0;
  int   sat_ms = 0;                // contador con fuga: +1 por muestra en el tope, -1 por muestra normal
  float crudo_m = 0, crudo_v = 100;// media y varianza de la senal cruda (media movil de 1 s)
  float ultimo_crudo = 0;

  void iniciar(int ventana_ms, float primer_valor) {
    for (int s = 0; s < 4; s++) z[s][0] = z[s][1] = 0;
    n_ventana = ventana_ms < 10 ? 10 : (ventana_ms > VENTANA_MAX ? VENTANA_MAX : ventana_ms);
    for (int i = 0; i < VENTANA_MAX; i++) buf[i] = 0;
    pos = llenas = desde_recalculo = 0; suma_abs = suma_cuad = 0;
    sat_ms = 0; crudo_m = primer_valor; crudo_v = 100; ultimo_crudo = primer_valor;
  }

  float filtrar(float x) {         // biquads en forma directa II transpuesta
    for (int s = 0; s < 4; s++) {
      float y = SOS[s][0] * x + z[s][0];
      z[s][0] = SOS[s][1] * x - SOS[s][3] * y + z[s][1];
      z[s][1] = SOS[s][2] * x - SOS[s][4] * y;
      x = y;
    }
    return x;
  }

  void muestra(float mv, const Config &c) {
    ultimo_crudo = mv;
    if (mv < c.sat_bajo_mv || mv > c.sat_alto_mv) { if (sat_ms < 100000) sat_ms++; }
    else if (sat_ms > 0) sat_ms--;
    float d = mv - crudo_m;
    crudo_m += d * (1.0f / 1000.0f);
    crudo_v += (d * d - crudo_v) * (1.0f / 1000.0f);
    float y = filtrar(mv - 1650.0f);                  // centra en la mitad de 3.3 V
    float viejo = buf[pos];
    buf[pos] = y;
    pos = (pos + 1) % n_ventana;
    if (llenas < n_ventana) llenas++;
    suma_abs += fabsf(y) - fabsf(viejo);
    suma_cuad += (double)y * y - (double)viejo * viejo;
    if (++desde_recalculo >= 1000) {                  // recalcula las sumas cada segundo (sin deriva numerica)
      desde_recalculo = 0; suma_abs = 0; suma_cuad = 0;
      for (int i = 0; i < llenas; i++) { suma_abs += fabsf(buf[i]); suma_cuad += (double)buf[i] * buf[i]; }
    }
  }

  float envolvente(bool rms) const {                  // mV
    if (llenas == 0) return 0;
    if (rms) return (float)sqrt(fmax(suma_cuad, 0.0) / llenas);
    return (float)(fmax(suma_abs, 0.0) / llenas);
  }
  float sd_crudo() const { return sqrtf(crudo_v > 0 ? crudo_v : 0); }
};

// ----------------------------------------------------------------------------------------------
// Calibracion: linea base del reposo, MVC del puno y de la apertura, y que sensor cierra
struct Calibracion {
  float base[2] = {0, 0}, sd[2] = {1, 1};     // envolvente en reposo (mV): media y desviacion
  float puno[2] = {0, 0}, abre[2] = {0, 0};   // envolvente de cada sensor en el puno y en la apertura (mV)
  int   ic = 0, io = 1;                       // sensor que cierra (flexores) y sensor que abre (extensores)
  bool  valida = false;
  const char *problema = "sin calibrar";
};

// Percentil p (0-100) de v[0..n-1]; ordena v en su lugar (insercion: n es chico)
inline float percentil(float *v, int n, float p) {
  for (int i = 1; i < n; i++) {
    float x = v[i]; int j = i - 1;
    while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; }
    v[j + 1] = x;
  }
  if (n <= 0) return 0;
  float k = p / 100.0f * (n - 1);
  int i0 = (int)k; int i1 = i0 + 1 < n ? i0 + 1 : i0;
  return v[i0] + (v[i1] - v[i0]) * (k - i0);
}

// Reposo: mediana y desviacion robusta (1.4826 x MAD), que ignoran picos sueltos durante la calibracion.
// tmp es un arreglo de trabajo del mismo tamano.
inline void estadisticas_reposo(const float *v, int n, float *tmp, float &base, float &sd) {
  for (int i = 0; i < n; i++) tmp[i] = v[i];
  base = percentil(tmp, n, 50);
  for (int i = 0; i < n; i++) tmp[i] = fabsf(v[i] - base);
  sd = 1.4826f * percentil(tmp, n, 50);
}
// Nivel de una contraccion de calibracion: percentil 90 de la envolvente en la meseta (0.5 a 3 s)
inline float nivel_contraccion(const float *v, int n, float *tmp) {
  for (int i = 0; i < n; i++) tmp[i] = v[i];
  return percentil(tmp, n, 90);
}

enum Estado : uint8_t { CALIBRANDO = 0, REPOSO = 1, CERRANDO = 2, ABRIENDO = 3, COCONTRACCION = 4,
                        ACTIVIDAD = 5, TIEMPO_LIMITE = 6, PARADA = 7 };
enum Motivo : uint8_t { NINGUNO = 0, BOTON = 1, ORDEN_SERIE = 2, ELECTRODO = 3, SATURACION = 4,
                        SENAL_PLANA = 5, MUESTREO_ATRASADO = 6, CALIBRACION = 7 };
enum Modo : uint8_t { DOS_CANALES = 0, PROPORCIONAL = 1 };

inline const char *nombre_estado(uint8_t e) {
  static const char *n[] = {"calibrando", "reposo", "cerrando", "abriendo", "cocontraccion",
                            "actividad", "timeout", "parada"};
  return e < 8 ? n[e] : "?";
}
inline const char *nombre_motivo(uint8_t m) {
  static const char *n[] = {"-", "boton", "orden por serie", "electrodo suelto", "senal en el tope",
                            "senal plana", "muestreo atrasado", "calibracion no valida"};
  return m < 8 ? n[m] : "?";
}

// ----------------------------------------------------------------------------------------------
class Control {
 public:
  Config cfg;
  Canal canal[2];
  Calibracion cal;
  Modo modo = DOS_CANALES;
  Estado estado = CALIBRANDO;
  Motivo motivo = NINGUNO;

  // Salidas y variables visibles (para el Serial Plotter y las pruebas)
  float env[2] = {0, 0};          // envolvente de cada sensor (mV)
  float af = 0, ae = 0;           // actividad normalizada del flexor y del extensor (0 = reposo, 1 = MVC)
  float on_f = 1, on_e = 1;       // umbrales de actividad (fraccion de la MVC)
  float uc = 1, uo = 1;           // umbral de cierre (flexor) y de apertura (extensor)
  float dir = 0, dir_medio = 0, dir_margen = 0;   // patron: log(flexor / extensor) y su punto medio
  float cierre = 0;               // posicion de la mano: 0 = abierta, 1 = cerrada
  float objetivo = 0;
  int   orden = 0;                // ultima orden emitida: +1 cerrar, -1 abrir
  uint32_t n_ordenes = 0;         // contador de ordenes (las pruebas lo usan para contar activaciones)
  bool  servos_sueltos = false;   // en parada, tras abrir, se sueltan los servos

  void iniciar(float mv0, float mv1) {
    canal[0].iniciar(cfg.ventana_ms, mv0);
    canal[1].iniciar(cfg.ventana_ms, mv1);
    estado = CALIBRANDO; motivo = NINGUNO;
  }

  // ---- 1 kHz: una muestra de cada sensor
  void muestra(float mv0, float mv1) {
    canal[0].muestra(mv0, cfg);
    canal[1].muestra(mv1, cfg);
  }

  // ---- calibracion a partir de envolventes medidas (mV): reposo y niveles de puno y apertura
  void calibrar(const float base[2], const float sd[2], const float puno[2], const float abre[2]) {
    for (int c = 0; c < 2; c++) {
      cal.base[c] = base[c]; cal.sd[c] = sd[c] > 0.01f ? sd[c] : 0.01f;
      cal.puno[c] = puno[c]; cal.abre[c] = abre[c];
    }
    // El sensor que cierra es el que mas sube con el puno que con la apertura (sirve si los cables se cruzaron)
    float sel[2];
    for (int c = 0; c < 2; c++) {
      float dp = cal.puno[c] - cal.base[c], da = cal.abre[c] - cal.base[c];
      sel[c] = dp / (da > 0.001f ? da : 0.001f);
    }
    cal.ic = sel[0] >= sel[1] ? 0 : 1;
    cal.io = 1 - cal.ic;
    actualizar_umbrales();
    float rf = cal.puno[cal.ic] - cal.base[cal.ic], re = cal.abre[cal.io] - cal.base[cal.io];
    cal.valida = true; cal.problema = "ok";
    if (rf <= 0 || cfg.k_sd * cal.sd[cal.ic] / rf > cfg.umbral_max_ok) { cal.valida = false; cal.problema = "el puno casi no se distingue del reposo"; }
    else if (re <= 0 || cfg.k_sd * cal.sd[cal.io] / re > cfg.umbral_max_ok) { cal.valida = false; cal.problema = "la apertura casi no se distingue del reposo"; }
    else if (dir_f - dir_o < cfg.sep_min) { cal.valida = false; cal.problema = "puno y apertura dan el mismo patron en los dos sensores"; }
    cierre = objetivo = 0; orden = 0; servos_sueltos = false; t_parada_ms = 0;
    t_activo_ms = t_reposo_ms = 0; cnt = 0; prev = 0; t_ult_puno = -100000; latch_ok = true; armado = false;
    if (cal.valida) { estado = REPOSO; motivo = NINGUNO; }
    else parar(CALIBRACION);
  }

  // ---- 100 Hz: decision. suelto = algun electrodo suelto; retraso_ms = atraso del muestreo
  void paso(bool suelto = false, uint32_t retraso_ms = 0) {
    env[0] = canal[0].envolvente(cfg.usar_rms);
    env[1] = canal[1].envolvente(cfg.usar_rms);
    if (estado == CALIBRANDO) return;
    normalizar();
    vigilar(suelto, retraso_ms);
    if (estado == PARADA) {
      objetivo = 0;                                             // abre la mano...
      t_parada_ms += PASO_MS;
      if (t_parada_ms >= cfg.t_soltar_ms) servos_sueltos = true; // ...y luego suelta los servos
      mover();
      return;
    }
    if (modo == PROPORCIONAL) paso_proporcional(); else paso_dos_canales();
    mover();
  }

  // ---- parada segura y reanudar
  void parar(Motivo m) {
    if (estado != PARADA) { t_parada_ms = 0; }
    estado = PARADA; motivo = m; orden = 0; cnt = 0;
  }
  // Reanuda solo si las condiciones son seguras; vuelve a REPOSO y exige reposo antes de la proxima orden
  bool reanudar(bool suelto = false) {
    if (estado != PARADA) return true;
    if (!cal.valida || suelto || canal[0].sat_ms >= (int)cfg.t_sat_ms || canal[1].sat_ms >= (int)cfg.t_sat_ms) return false;
    estado = REPOSO; motivo = NINGUNO; servos_sueltos = false; t_plana_ms[0] = t_plana_ms[1] = 0;
    t_suelto_ms = 0; t_reposo_ms = 0; armado = false; cnt = 0; t_activo_ms = 0;
    return true;
  }
  void cambiar_modo(Modo m) { modo = m; cnt = 0; armado = false; t_activo_ms = 0; }
  void fijar_cierre(float v) { cierre = objetivo = v; }   // solo para pruebas

 private:
  float dir_f = 1, dir_o = -1;     // patron del puno y de la apertura calibrados
  float af_abre = 0, ae_puno = 0;  // actividad cruzada calibrada
  uint32_t t_activo_ms = 0, t_reposo_ms = 0, t_parada_ms = 0, t_suelto_ms = 0, t_plana_ms[2] = {0, 0}, t_prop = 0;
  int cnt = 0, prev = 0;           // antirrebote de la decision
  int32_t t_ult_puno = -100000, t_ms = 0;
  bool latch_ok = true;            // una orden por contraccion
  bool armado = false;             // tras calibrar, reanudar o cambiar de modo, la primera orden exige reposo
  bool activo_f = false, activo_e = false;
  const float EPS = 0.05f;

  void actualizar_umbrales() {
    int ic = cal.ic, io = cal.io;
    float rf = cal.puno[ic] - cal.base[ic]; if (rf < 0.01f) rf = 0.01f;
    float re = cal.abre[io] - cal.base[io]; if (re < 0.01f) re = 0.01f;
    on_f = cfg.k_sd * cal.sd[ic] / rf; if (on_f < cfg.umbral_min) on_f = cfg.umbral_min;
    on_e = cfg.k_sd * cal.sd[io] / re; if (on_e < cfg.umbral_min) on_e = cfg.umbral_min;
    af_abre = (cal.abre[ic] - cal.base[ic]) / rf;           // flexor durante la apertura (fraccion de su MVC)
    ae_puno = (cal.puno[io] - cal.base[io]) / re;           // extensor durante el puno
    uc = af_abre + cfg.frac_cierre * (1.0f - af_abre); if (uc < on_f) uc = on_f;
    uo = cfg.frac_apertura; if (uo < on_e) uo = on_e;
    dir_f = logf((1.0f + EPS) / ((ae_puno > 0 ? ae_puno : 0) + EPS));
    dir_o = logf(((af_abre > 0 ? af_abre : 0) + EPS) / (1.0f + EPS));
    dir_medio = 0.5f * (dir_f + dir_o);
    dir_margen = cfg.margen_dir * 0.5f * (dir_f - dir_o);
  }

  void normalizar() {
    int ic = cal.ic, io = cal.io;
    float rf = cal.puno[ic] - cal.base[ic]; if (rf < 0.01f) rf = 0.01f;
    float re = cal.abre[io] - cal.base[io]; if (re < 0.01f) re = 0.01f;
    af = (env[ic] - cal.base[ic]) / rf;
    ae = (env[io] - cal.base[io]) / re;
    dir = logf(((af > 0 ? af : 0) + EPS) / ((ae > 0 ? ae : 0) + EPS));
  }

  // Umbral adaptativo: con la persona en reposo, la linea base y su desviacion siguen al ruido real
  void adaptar() {
    float alfa = (PASO_MS / 1000.0f) / cfg.tau_adapt_s;
    for (int c = 0; c < 2; c++) {
      float d = env[c] - cal.base[c];
      cal.base[c] += alfa * d;
      float v = cal.sd[c] * cal.sd[c];
      v += alfa * (d * d - v);
      cal.sd[c] = sqrtf(v > 1e-4f ? v : 1e-4f);
    }
    actualizar_umbrales();
  }

  void vigilar(bool suelto, uint32_t retraso_ms) {
    t_suelto_ms = suelto ? t_suelto_ms + PASO_MS : 0;
    for (int c = 0; c < 2; c++) t_plana_ms[c] = canal[c].sd_crudo() < cfg.sd_plana_mv ? t_plana_ms[c] + PASO_MS : 0;
    if (estado == PARADA) return;
    if (retraso_ms > cfg.t_watchdog_ms) parar(MUESTREO_ATRASADO);
    else if (t_suelto_ms >= cfg.t_suelto_ms) parar(ELECTRODO);
    else if (canal[0].sat_ms >= (int)cfg.t_sat_ms || canal[1].sat_ms >= (int)cfg.t_sat_ms) parar(SATURACION);
    else if (t_plana_ms[0] >= cfg.t_plana_ms || t_plana_ms[1] >= cfg.t_plana_ms) parar(SENAL_PLANA);
  }

  // Actividad con histeresis y reposo (tambien gestiona el timeout y la adaptacion del umbral)
  bool actividad() {
    activo_f = af > (activo_f ? cfg.histeresis * on_f : on_f);
    activo_e = ae > (activo_e ? cfg.histeresis * on_e : on_e);
    bool hay = activo_f || activo_e;
    if (hay) { t_activo_ms += PASO_MS; t_reposo_ms = 0; }
    else { t_reposo_ms += PASO_MS; t_activo_ms = 0; }
    if (t_reposo_ms >= (uint32_t)cfg.reposo_orden_ms) { latch_ok = true; armado = true; }
    if (!hay && t_reposo_ms >= (uint32_t)cfg.reposo_adapt_ms && estado != TIEMPO_LIMITE) adaptar();
    if (estado == TIEMPO_LIMITE) {                                       // sale del timeout tras relajar 1 s
      if (t_reposo_ms >= cfg.t_salir_timeout_ms) estado = REPOSO;
      return false;
    }
    if (t_activo_ms > cfg.t_max_activo_ms) { estado = TIEMPO_LIMITE; orden = 0; cnt = 0; objetivo = cierre; return false; }
    return hay;
  }

  void paso_dos_canales() {
    t_ms += PASO_MS;
    if (!actividad()) {
      if (estado != TIEMPO_LIMITE) estado = REPOSO;
      cnt = 0; prev = 0;
      return;                                                     // en reposo y en timeout la mano se queda quieta
    }
    bool cierra = af > uc && dir > dir_medio + dir_margen;                 // patron claramente de puno
    bool abre = ae > uo && af < uc && dir < dir_medio - dir_margen;        // patron claramente de apertura
    int d = cierra ? 1 : (abre ? -1 : 0);
    if (d == 1) t_ult_puno = t_ms;
    if (d == -1 && t_ms - t_ult_puno < cfg.refractario_ms) d = 0; // rebote de los extensores al soltar el puno
    bool ambigua = activo_f && activo_e && fabsf(dir - dir_medio) <= dir_margen;
    cnt = (d != 0 && d == prev) ? cnt + 1 : (d != 0 ? 1 : 0);
    prev = d;
    int necesita = (d == 1 ? cfg.deb_cierre_ms : cfg.deb_apertura_ms) / PASO_MS;
    if (d != 0 && cnt >= necesita) {
      float destino = d == 1 ? 1.0f : 0.0f;
      // Una orden por contraccion: repetir la misma orden exige reposo, salvo que la mano no este ya ahi
      if (armado && (destino != objetivo || latch_ok)) {
        orden = d; n_ordenes++; latch_ok = false;
        objetivo = destino;
      }
      estado = d == 1 ? CERRANDO : ABRIENDO;
    } else if (d == 0 && ambigua) {
      estado = COCONTRACCION;                                     // los dos sensores, patron ambiguo: no da ordenes
    } else if (d == 0) {
      estado = ACTIVIDAD;                                         // actividad que no es orden: no se mueve
    }
  }

  // Un canal (flexor): el cierre es proporcional a su actividad, desde el umbral (0) hasta act_lleno (1).
  // Si hay segundo sensor y veto_extensor, el extensor solo se usa para no cerrar con un patron de apertura
  // y para congelar la mano ante una cocontraccion.
  void paso_proporcional() {
    t_ms += PASO_MS;
    actividad();
    if (estado == TIEMPO_LIMITE) { objetivo = cierre; t_prop = 0; return; }   // congela la mano hasta que relajes
    if (cfg.veto_extensor) {
      if (activo_e && ae > uo && dir < dir_medio - dir_margen) { estado = ABRIENDO; objetivo = 0; t_prop = 0; return; }
      if (activo_f && activo_e && fabsf(dir - dir_medio) <= dir_margen) { estado = COCONTRACCION; objetivo = cierre; return; }
    }
    if (!activo_f) { estado = REPOSO; objetivo = 0; t_prop = 0; return; }   // al relajar, la mano se abre
    t_prop += PASO_MS;
    estado = CERRANDO;
    if (t_prop < (uint32_t)cfg.deb_cierre_ms) return;                    // antirrebote antes de seguir la fuerza
    float rango = cfg.act_lleno - on_f; if (rango < 0.05f) rango = 0.05f;
    float x = (af - on_f) / rango;
    objetivo = x < 0 ? 0 : (x > 1 ? 1 : x);
  }

  void mover() {                                                   // limita la velocidad de la mano
    float paso_max = cfg.vel_max * PASO_MS / 1000.0f;
    float d = objetivo - cierre;
    if (d > paso_max) d = paso_max;
    if (d < -paso_max) d = -paso_max;
    cierre += d;
  }
};

}  // namespace emg
