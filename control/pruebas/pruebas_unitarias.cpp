// pruebas_unitarias.cpp - Prueba cada requisito del control (control_emg.h) con senales sinteticas.
// Compilar y correr:  g++ -O2 -std=c++17 -I../arduino/mano_emg_control pruebas_unitarias.cpp -o pruebas && ./pruebas
// Sale con codigo 1 si alguna prueba falla.
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include "control_emg.h"

using namespace emg;

static int fallas = 0, total = 0;
static void revisar(bool ok, const char *nombre, const char *detalle) {
  total++; if (!ok) fallas++;
  printf("%s  %-58s %s\n", ok ? "PASA " : "FALLA", nombre, detalle);
}

// Generador de ruido gaussiano reproducible (EMG sintetica = ruido blanco escalado)
struct Ruido {
  uint64_t s = 88172645463325252ull;
  double u() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return ((s >> 11) + 0.5) * (1.0 / 9007199254740992.0); }
  double n() { return sqrt(-2 * log(u())) * cos(6.283185307179586 * u()); }
};

// Banco de pruebas: alimenta el control con amplitudes dadas (mV de ruido) y cuenta ordenes
struct Banco {
  Control c; Ruido r; uint32_t ordenes = 0; int ultimo_estado = REPOSO; int max_estado_cc = 0;
  bool suelto = false; uint32_t retraso = 0;
  float fijo[2] = {-1, -1};     // si >= 0, la senal cruda queda fija en ese valor (tope o senal plana)
  void correr(int ms, float af, float ae, std::vector<float> *e0 = nullptr, std::vector<float> *e1 = nullptr) {
    for (int i = 0; i < ms; i++) {
      float x0 = fijo[0] >= 0 ? fijo[0] : 1650 + af * (float)r.n();
      float x1 = fijo[1] >= 0 ? fijo[1] : 1650 + ae * (float)r.n();
      c.muestra(x0, x1);
      if (i % 10 == 9) {
        uint32_t antes = c.n_ordenes;
        c.paso(suelto, retraso);
        ordenes += c.n_ordenes - antes; ultimo_estado = c.estado;
        if (c.estado == COCONTRACCION) max_estado_cc++;
        if (e0) e0->push_back(c.env[0]);
        if (e1) e1->push_back(c.env[1]);
      }
    }
  }
  // Calibracion como la del firmware: 7 s de reposo (usa 2-7 s), 3 punos y 3 aperturas de 3 s (usa 0.5-3 s)
  void calibrar(float rf, float re, float pf, float pe, float of, float oe) {
    c.iniciar(1650, 1650);
    std::vector<float> a0, a1, tmp(1000);
    correr(2000, rf, re); correr(5000, rf, re, &a0, &a1);
    float base[2], sd[2], puno[2] = {0, 0}, abre[2] = {0, 0};
    estadisticas_reposo(a0.data(), (int)a0.size(), tmp.data(), base[0], sd[0]);
    estadisticas_reposo(a1.data(), (int)a1.size(), tmp.data(), base[1], sd[1]);
    for (int rep = 0; rep < 3; rep++) {
      for (int tipo = 0; tipo < 2; tipo++) {
        std::vector<float> b0, b1;
        correr(500, tipo ? of : pf, tipo ? oe : pe); correr(2500, tipo ? of : pf, tipo ? oe : pe, &b0, &b1);
        float *dest = tipo ? abre : puno;
        dest[0] += nivel_contraccion(b0.data(), (int)b0.size(), tmp.data()) / 3;
        dest[1] += nivel_contraccion(b1.data(), (int)b1.size(), tmp.data()) / 3;
        correr(2500, rf, re);
      }
    }
    c.calibrar(base, sd, puno, abre);
  }
};

// Amplitudes de la persona sintetica (mV de ruido antes del filtro)
const float RF = 3, RE = 3;          // reposo
const float PF = 30, PE = 12;        // puno: flexor fuerte, extensor co-activado
const float OF = 6, OE = 30;         // apertura: extensor fuerte, flexor algo activo

int main() {
  char d[200];
  printf("Pruebas del control EMG (control_emg.h)\n\n");

  // 1. Envolvente: ventana deslizante exacta, RMS y MAV, y filtro
  {
    Canal ca; Config cfg; ca.iniciar(100, 1650); Canal copia; copia.iniciar(100, 1650);
    Ruido r; std::vector<float> y; double err = 0;
    for (int i = 0; i < 5000; i++) {
      float x = 1650 + 20 * (float)r.n() * (i > 2000 ? 2.0f : 1.0f);
      ca.muestra(x, cfg); y.push_back(copia.filtrar(x - 1650));
      if (i > 200 && i % 37 == 0) {
        double s2 = 0, s1 = 0; for (int k = i - 99; k <= i; k++) { s2 += (double)y[k] * y[k]; s1 += fabs(y[k]); }
        err = std::max(err, fabs(ca.envolvente(true) - sqrt(s2 / 100)) / sqrt(s2 / 100));
        err = std::max(err, fabs(ca.envolvente(false) - s1 / 100) / (s1 / 100));
      }
    }
    snprintf(d, sizeof d, "error maximo frente al calculo directo: %.1e", err);
    revisar(err < 1e-3, "Envolvente RMS y MAV en ventana deslizante de 100 ms", d);
    auto amp = [&](float f, bool rms) {
      Canal k; Config c2; k.iniciar(100, 1650);
      for (int i = 0; i < 3000; i++) k.muestra(1650 + 100 * sinf(6.2831853f * f * i / 1000.0f), c2);
      return k.envolvente(rms);
    };
    float r100 = amp(100, true), m100 = amp(100, false);
    snprintf(d, sizeof d, "RMS/MAV con un seno de 100 Hz = %.3f (teorico 1.111)", r100 / m100);
    revisar(fabsf(r100 / m100 - 1.1107f) < 0.02f, "RMS y MAV coinciden con la teoria", d);
    float a60 = 20 * log10f(amp(60, true) / r100), a120 = 20 * log10f(amp(120, true) / r100), a10 = 20 * log10f(amp(10, true) / r100);
    snprintf(d, sizeof d, "60 Hz %.0f dB, 120 Hz %.0f dB, 10 Hz %.0f dB respecto de 100 Hz", a60, a120, a10);
    revisar(a60 < -20 && a120 < -20 && a10 < -20, "Filtro: quita la red (60/120 Hz) y el movimiento (10 Hz)", d);
  }

  // 2. Normalizacion a linea base y MVC
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    // La MVC es el percentil 90 de la envolvente en la contraccion maxima: ahi la actividad normalizada vale 1
    std::vector<float> vf, ve, tmp(1000); float sf = 0, se = 0; int n = 0;
    b.correr(3000, RF, RE); for (int i = 0; i < 100; i++) { b.correr(10, RF, RE); sf += b.c.af; se += b.c.ae; n++; }
    sf /= n; se /= n;
    b.correr(500, PF, PE); for (int i = 0; i < 250; i++) { b.correr(10, PF, PE); vf.push_back(b.c.af); }
    b.correr(2000, RF, RE); b.correr(500, OF, OE); for (int i = 0; i < 250; i++) { b.correr(10, OF, OE); ve.push_back(b.c.ae); }
    float pf = percentil(vf.data(), (int)vf.size(), 90), pe = percentil(ve.data(), (int)ve.size(), 90);
    snprintf(d, sizeof d, "reposo %.2f / %.2f; percentil 90 en el puno (flexor) %.2f y en la apertura (extensor) %.2f", sf, se, pf, pe);
    revisar(b.c.cal.valida && fabsf(sf) < 0.08f && fabsf(se) < 0.08f && fabsf(pf - 1) < 0.1f && fabsf(pe - 1) < 0.1f,
            "Normalizacion: reposo = 0 y MVC = 1 en cada canal", d);
  }

  // 3. Umbral adaptativo
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    float base0 = b.c.cal.base[0], on0 = b.c.on_f; uint32_t o0 = b.ordenes;
    for (int s = 0; s < 60; s++) { float k = 1.0f + s / 60.0f; b.correr(1000, RF * k, RE * k); }   // el ruido de reposo sube al doble
    b.correr(30000, 2 * RF, 2 * RE);
    float base1 = b.c.cal.base[0], on1 = b.c.on_f;
    snprintf(d, sizeof d, "linea base x%.2f, umbral %.2f -> %.2f (min %.2f), ordenes %u", base1 / base0, on0, on1, b.c.cfg.umbral_min, b.ordenes - o0);
    revisar(base1 / base0 > 1.6f && on1 >= b.c.cfg.umbral_min && b.ordenes == o0, "Umbral adaptativo: sigue al ruido de reposo sin dar ordenes", d);
    float bb = b.c.cal.base[0]; b.correr(5000, PF, PE); float ba = b.c.cal.base[0];
    snprintf(d, sizeof d, "linea base antes %.2f, despues de 5 s de puno %.2f mV", bb, ba);
    revisar(fabsf(ba - bb) / bb < 0.01f, "Umbral adaptativo: no se adapta durante la actividad", d);
  }

  // 4. Abrir y cerrar con dos canales, y 5. reposo estable
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE); uint32_t o0 = b.ordenes;
    b.correr(1000, PF, PE); float c1 = b.c.cierre; b.correr(2000, RF, RE); float c2 = b.c.cierre;
    b.correr(1000, OF, OE); float c3 = b.c.cierre; b.correr(2000, RF, RE); float c4 = b.c.cierre;
    snprintf(d, sizeof d, "tras 1 s de puno %.2f, en reposo %.2f, tras 1 s de apertura %.2f, en reposo %.2f; ordenes %u", c1, c2, c3, c4, b.ordenes - o0);
    revisar(c1 > 0.99f && c2 > 0.99f && c3 < 0.01f && c4 < 0.01f && b.ordenes - o0 == 2, "Abrir/cerrar con dos canales (puno cierra, apertura abre)", d);
    o0 = b.ordenes; b.c.fijar_cierre(0.5f); b.correr(300000, RF, RE);
    snprintf(d, sizeof d, "5 min de reposo: %u ordenes, posicion %.2f (empezo en 0.50)", b.ordenes - o0, b.c.cierre);
    revisar(b.ordenes == o0 && fabsf(b.c.cierre - 0.5f) < 1e-6f, "Reposo: 5 min sin activaciones falsas, la mano no se mueve", d);
  }

  // 6. Cocontraccion: los dos sensores activos con un patron intermedio -> no da ordenes
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE);
    float g0 = b.c.cal.base[0] / RF, g1 = b.c.cal.base[1] / RE;           // mV de envolvente por mV de ruido
    float aF = 0.8f, aE = aF / expf(b.c.dir_medio);                        // patron justo en el punto medio
    float ampF = (b.c.cal.base[b.c.cal.ic] + aF * (b.c.cal.puno[b.c.cal.ic] - b.c.cal.base[b.c.cal.ic])) / g0;
    float ampE = (b.c.cal.base[b.c.cal.io] + aE * (b.c.cal.abre[b.c.cal.io] - b.c.cal.base[b.c.cal.io])) / g1;
    b.c.fijar_cierre(0.5f); uint32_t o0 = b.ordenes; b.max_estado_cc = 0;
    b.correr(3000, ampF, ampE);
    snprintf(d, sizeof d, "3 s de cocontraccion: %d pasos en COCONTRACCION de 300, %u ordenes, posicion %.2f", b.max_estado_cc, b.ordenes - o0, b.c.cierre);
    revisar(b.max_estado_cc > 200 && b.ordenes == o0 && fabsf(b.c.cierre - 0.5f) < 1e-6f, "Anti-cocontraccion: patron ambiguo -> la mano no se mueve", d);
  }

  // 7. Refractario: el rebote de los extensores al soltar el puno no abre la mano
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE); b.correr(1500, PF, PE); b.correr(200, RF, RE); b.correr(300, OF, OE);
    float c1 = b.c.cierre; b.correr(1500, RF, RE); b.correr(800, OF, OE); float c2 = b.c.cierre;
    snprintf(d, sizeof d, "rebote a los 0.2 s: posicion %.2f; apertura 1.5 s despues: %.2f", c1, c2);
    revisar(c1 > 0.99f && c2 < 0.01f, "Refractario de 1 s tras el puno", d);
  }

  // 8. Una orden por contraccion aunque la senal titubee
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE); uint32_t o0 = b.ordenes;
    for (int i = 0; i < 6; i++) { b.correr(400, PF, PE); b.correr(60, PF * 0.4f, PE * 0.4f); }
    snprintf(d, sizeof d, "puno de 2.8 s con 6 caidas breves: %u orden(es)", b.ordenes - o0);
    revisar(b.ordenes - o0 == 1, "Una orden por contraccion", d);
  }

  // 9. Timeout de actividad continua
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE); int t_timeout = -1;
    for (int ms = 0; ms < 20000; ms += 10) { b.correr(10, PF, PE); if (t_timeout < 0 && b.c.estado == TIEMPO_LIMITE) t_timeout = ms; }
    uint32_t o0 = b.ordenes; b.c.fijar_cierre(0.0f); b.correr(2000, PF, PE);
    bool quieta = b.c.cierre == 0.0f && b.ordenes == o0;
    b.correr(500, RF, RE); bool sigue = b.c.estado == TIEMPO_LIMITE; b.correr(700, RF, RE); bool sale = b.c.estado == REPOSO;
    b.correr(1000, PF, PE); bool vuelve = b.c.cierre > 0.99f;
    snprintf(d, sizeof d, "timeout a los %.2f s; quieta %d; sigue tras 0.5 s de reposo %d; sale tras 1.2 s %d; vuelve a cerrar %d",
             t_timeout / 1000.0, quieta, sigue, sale, vuelve);
    revisar(t_timeout >= 15000 && t_timeout <= 15100 && quieta && sigue && sale && vuelve, "Timeout: 15 s de actividad continua congela la mano", d);
  }

  // 10-14. Parada segura
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE);
    b.correr(2000, RF, RE); b.correr(1000, PF, PE); b.correr(1000, RF, RE);
    b.c.parar(BOTON); int t_abre = -1, t_suelta = -1;
    for (int ms = 0; ms < 1500; ms += 10) { b.correr(10, RF, RE); if (t_abre < 0 && b.c.cierre <= 0.0f) t_abre = ms; if (t_suelta < 0 && b.c.servos_sueltos) t_suelta = ms; }
    uint32_t o0 = b.ordenes; b.correr(1000, PF, PE); bool ignora = b.ordenes == o0 && b.c.estado == PARADA;
    bool reanuda = b.c.reanudar(false); b.correr(500, PF, PE); bool espera = b.ordenes == o0;
    b.correr(500, RF, RE); b.correr(1000, PF, PE); bool obedece = b.c.cierre > 0.99f;
    snprintf(d, sizeof d, "abre en %.2f s, suelta servos a %.2f s, ignora punos %d, reanuda %d, exige reposo %d, obedece %d",
             t_abre / 1000.0, t_suelta / 1000.0, ignora, reanuda, espera, obedece);
    revisar(t_abre >= 0 && t_abre <= 600 && t_suelta >= 900 && t_suelta <= 1100 && ignora && reanuda && espera && obedece,
            "Parada segura por boton: abre, suelta los servos y se reanuda", d);
  }
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE); b.correr(2000, RF, RE);
    b.suelto = true; b.correr(200, RF, RE); b.suelto = false; bool breve = b.c.estado != PARADA;
    b.correr(500, RF, RE); b.suelto = true; b.correr(400, RF, RE);
    bool para = b.c.estado == PARADA && b.c.motivo == ELECTRODO;
    bool no_reanuda = !b.c.reanudar(true); b.suelto = false; bool reanuda = b.c.reanudar(false);
    snprintf(d, sizeof d, "suelto 0.2 s: sigue %d; 0.4 s: parada %d; no reanuda suelto %d; reanuda %d", breve, para, no_reanuda, reanuda);
    revisar(breve && para && no_reanuda && reanuda, "Parada segura por electrodo suelto (0.3 s)", d);
  }
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE); b.correr(2000, RF, RE);
    for (int i = 0; i < 5; i++) { b.fijo[1] = 3300; b.correr(300, RF, RE); b.fijo[1] = -1; b.correr(500, RF, RE); }
    bool breves = b.c.estado != PARADA;
    b.fijo[1] = 3300; int t = -1; for (int ms = 0; ms < 3000; ms += 10) { b.correr(10, RF, RE); if (t < 0 && b.c.estado == PARADA) t = ms; }
    snprintf(d, sizeof d, "5 toques de 0.3 s: sigue %d; en el tope fijo: parada a los %.2f s (%s)", breves, t / 1000.0, nombre_motivo(b.c.motivo));
    revisar(breves && t >= 1400 && t <= 1700 && b.c.motivo == SATURACION, "Parada segura por senal en el tope (1.5 s)", d);
  }
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE); b.correr(2000, RF, RE);
    b.fijo[0] = 1650; int t = -1; for (int ms = 0; ms < 6000; ms += 10) { b.correr(10, RF, RE); if (t < 0 && b.c.estado == PARADA) t = ms; }
    snprintf(d, sizeof d, "senal fija en 1650 mV: parada a los %.2f s (%s)", t / 1000.0, nombre_motivo(b.c.motivo));
    revisar(t > 0 && t < 6000 && b.c.motivo == SENAL_PLANA, "Parada segura por senal plana (sensor apagado)", d);
  }
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE); b.correr(2000, RF, RE);
    b.retraso = 30; b.correr(100, RF, RE); bool tolera = b.c.estado != PARADA;
    b.retraso = 80; b.correr(10, RF, RE); bool para = b.c.estado == PARADA && b.c.motivo == MUESTREO_ATRASADO;
    snprintf(d, sizeof d, "atraso de 30 ms: sigue %d; atraso de 80 ms: parada %d", tolera, para);
    revisar(tolera && para, "Parada segura por muestreo atrasado (watchdog 50 ms)", d);
  }
  {
    Banco b; b.calibrar(RF, RE, RF * 1.1f, RE, OF, OE);
    bool rechaza = !b.c.cal.valida && b.c.estado == PARADA && b.c.motivo == CALIBRACION && !b.c.reanudar(false);
    snprintf(d, sizeof d, "puno casi igual al reposo: %s", b.c.cal.problema);
    revisar(rechaza, "Calibracion no valida -> la mano no arranca", d);
  }

  // 15. Modo proporcional (un canal)
  {
    Banco b; b.calibrar(RF, RE, PF, PE, OF, OE); b.c.cambiar_modo(PROPORCIONAL); b.correr(2000, RF, RE);
    float g0 = b.c.cal.base[b.c.cal.ic] / RF;
    float niveles[] = {0.25f, 0.35f, 0.45f, 0.55f, 0.8f}; float prev = -1, err = 0; bool monotona = true; char lista[120] = ""; int n = 0;
    for (float a : niveles) {
      float amp = (b.c.cal.base[b.c.cal.ic] + a * (b.c.cal.puno[b.c.cal.ic] - b.c.cal.base[b.c.cal.ic])) / g0;
      b.correr(1000, amp, RE);
      float ma = 0, mc = 0;                                   // promedios del ultimo medio segundo
      for (int i = 0; i < 50; i++) { b.correr(10, amp, RE); ma += b.c.af / 50; mc += b.c.cierre / 50; }
      float esperado = std::min(1.0f, std::max(0.0f, (ma - b.c.on_f) / (b.c.cfg.act_lleno - b.c.on_f)));
      err = std::max(err, fabsf(mc - esperado));
      if (mc < prev - 0.02f) monotona = false;
      prev = mc;
      n += snprintf(lista + n, sizeof lista - n, "%.0f%%->%.2f ", ma * 100, mc);
    }
    b.correr(1500, RF, RE); float reposo = b.c.cierre;
    b.correr(1500, OF, OE); float apertura = b.c.cierre;
    snprintf(d, sizeof d, "%s| reposo %.2f | apertura %.2f | error %.2f", lista, reposo, apertura, err);
    revisar(monotona && err < 0.1f && reposo < 0.01f && apertura < 0.05f, "Apertura proporcional con un canal (y veto del extensor)", d);
  }

  // 16. Calibracion robusta y 17. sensores cruzados
  {
    std::vector<float> v(500), tmp(500); Ruido r;
    for (int i = 0; i < 500; i++) v[i] = 10 + (float)r.n() + (i % 20 == 0 ? 40.0f : 0.0f);   // 5 % de picos
    float base, sd; estadisticas_reposo(v.data(), 500, tmp.data(), base, sd);
    double m = 0, s2 = 0; for (float x : v) m += x; m /= 500; for (float x : v) s2 += (x - m) * (x - m); double sdn = sqrt(s2 / 500);
    snprintf(d, sizeof d, "con picos: mediana %.2f y DE robusta %.2f (media %.2f, DE %.2f); real 10 y 1", base, sd, m, sdn);
    revisar(fabsf(base - 10) < 0.3f && fabsf(sd - 1) < 0.3f, "Calibracion robusta a picos sueltos en el reposo", d);
  }
  {
    Banco b; b.calibrar(RE, RF, PE, PF, OE, OF);      // los cables al reves: el sensor 2 ve el puno
    b.correr(2000, RE, RF); b.correr(1000, PE, PF); float c1 = b.c.cierre; b.correr(2000, RE, RF); b.correr(1000, OE, OF);
    snprintf(d, sizeof d, "sensor que cierra = %d; puno -> %.2f; apertura -> %.2f", b.c.cal.ic + 1, c1, b.c.cierre);
    revisar(b.c.cal.ic == 1 && c1 > 0.99f && b.c.cierre < 0.01f, "Sensores cruzados: la calibracion los asigna sola", d);
  }

  printf("\n%d de %d pruebas pasan\n", total - fallas, total);
  return fallas ? 1 : 0;
}
