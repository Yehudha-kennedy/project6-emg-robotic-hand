// prueba_sketch.cpp - Compila mano_emg_control.ino en la PC con un Arduino falso y lo prueba de punta a punta:
// una persona sintetica sigue las instrucciones de la calibracion (lee lo que imprime el sketch), luego
// cierra y abre, se pulsa BOOT (parada y reanudar), se suelta un electrodo y se cambia al modo proporcional.
#include "Arduino.h"
#include "ESP32Servo.h"
#include <vector>
#include <map>
#include <climits>
namespace sim {
  uint64_t t_us = 0; std::deque<char> entrada; std::vector<Escritura> escrituras; int conectados = 0;
  std::function<float(int, uint64_t)> adc; std::function<int(int, uint64_t)> digital;
  std::function<void(const std::string &)> al_imprimir;
}
SerialFalso Serial;
void Servo::write(int a) { sim::escrituras.push_back({sim::t_us, pin_, a}); }
#include "../../arduino/mano_emg_control/mano_emg_control.ino"

// ---- persona sintetica: amplitud de ruido (mV) de cada sensor segun lo que hace
enum Accion { REPOSA, PUNO, ABRE };
static Accion accion = REPOSA; static std::string ultima_orden;
static uint64_t s = 88172645463325252ull;
static double gauss() { auto u = [] { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return ((s >> 11) + 0.5) / 9007199254740992.0; };
                        return sqrt(-2 * log(u())) * cos(6.283185307179586 * u()); }
static float amp(int pin) {
  bool flex = pin == 34;
  if (accion == PUNO) return flex ? 30 : 12;
  if (accion == ABRE) return flex ? 6 : 30;
  return 3;
}
static int fallas = 0;
static void revisar(bool ok, const char *n, const std::string &d) { if (!ok) fallas++; printf("%s  %-52s %s\n", ok ? "PASA " : "FALLA", n, d.c_str()); }
static int angulo_de(int pin) { for (auto it = sim::escrituras.rbegin(); it != sim::escrituras.rend(); ++it) if (it->pin == pin) return it->angulo; return -1; }
static bool todos(int a) { for (int i = 0; i < N_SERVOS; i++) if (angulo_de(PIN_SERVO[i]) != a) return false; return true; }
static void correr_ms(int ms) { uint64_t fin = sim::t_us + (uint64_t)ms * 1000; while (sim::t_us < fin) loop(); }

int main() {
  bool boton = false, suelto = false;
  std::string registro;
  sim::adc = [](int pin, uint64_t) { return (float)(1650 + amp(pin) * gauss()); };
  sim::digital = [&](int pin, uint64_t) { if (pin == 0) return boton ? LOW : HIGH; return (suelto && pin == 32) ? HIGH : LOW; };
  sim::al_imprimir = [&](const std::string &t) {
    if (t.rfind("act_flex:", 0) != 0) registro += t;                    // guarda los mensajes (no las lineas del grafico)
    if (t.find("CIERRA EL PUNO") != std::string::npos) ultima_orden = "puno";
    if (t.find("ABRE Y ESTIRA") != std::string::npos) ultima_orden = "abre";
    if (t.find(">>> YA") != std::string::npos) accion = ultima_orden == "puno" ? PUNO : ABRE;   // la persona obedece
    if (t.find("Relaja.") != std::string::npos) accion = REPOSA;
  };
  printf("Prueba de mano_emg_control.ino con un ESP32 simulado\n\n");
  setup();
  uint64_t fin_setup = sim::t_us;
  revisar(ctl.cal.valida && ctl.estado == emg::REPOSO, "Calibracion guiada por el Monitor Serie",
          "valida; duro " + std::to_string((int)(sim::t_us / 1000000)) + " s; cierra el sensor " + std::to_string(ctl.cal.ic + 1));
  correr_ms(3000);
  revisar(todos(ANG_ABIERTO[0]) && sim::conectados == N_SERVOS, "Empieza con la mano abierta y los 5 servos conectados", "");
  accion = PUNO; correr_ms(1500); bool cerro = todos(ANG_CERRADO[0]);
  accion = REPOSA; correr_ms(3000); bool sigue = todos(ANG_CERRADO[0]);
  accion = ABRE; correr_ms(1500); bool abrio = todos(ANG_ABIERTO[0]);
  accion = REPOSA; correr_ms(3000);
  revisar(cerro && sigue && abrio, "Puno cierra los 5 dedos, reposo los deja, abrir los abre",
          std::string("cerro ") + (cerro ? "si" : "no") + ", se mantuvo " + (sigue ? "si" : "no") + ", abrio " + (abrio ? "si" : "no"));
  accion = PUNO; correr_ms(1500); accion = REPOSA; correr_ms(1000);
  boton = true; correr_ms(100); boton = false; correr_ms(1500);
  bool parada = ctl.estado == emg::PARADA && todos(ANG_ABIERTO[0]) && sim::conectados == 0;
  accion = PUNO; correr_ms(1500); accion = REPOSA; bool ignora = sim::conectados == 0;
  boton = true; correr_ms(100); boton = false; correr_ms(1000);
  bool reanuda = ctl.estado == emg::REPOSO && sim::conectados == N_SERVOS;
  accion = PUNO; correr_ms(1500); bool obedece = todos(ANG_CERRADO[0]); accion = REPOSA; correr_ms(2000);
  revisar(parada && ignora && reanuda && obedece, "BOOT: parada segura (abre y suelta) y reanudar",
          std::string("parada ") + (parada ? "si" : "no") + ", ignora el puno " + (ignora ? "si" : "no") + ", reanuda " + (reanuda ? "si" : "no") + ", obedece " + (obedece ? "si" : "no"));
  suelto = true; correr_ms(600); suelto = false;
  bool electrodo = ctl.estado == emg::PARADA && ctl.motivo == emg::ELECTRODO && registro.find("electrodo suelto") != std::string::npos;
  sim::entrada.push_back('r'); correr_ms(1500);
  revisar(electrodo && ctl.estado == emg::REPOSO, "Electrodo suelto: parada con aviso; 'r' reanuda", electrodo ? "aviso impreso" : "sin aviso");
  sim::entrada.push_back('m'); correr_ms(1000);
  accion = PUNO; correr_ms(1500); int a_puno = angulo_de(PIN_SERVO[0]); accion = REPOSA; correr_ms(1500); int a_rep = angulo_de(PIN_SERVO[0]);
  revisar(ctl.modo == emg::PROPORCIONAL && a_puno == ANG_CERRADO[0] && a_rep == ANG_ABIERTO[0], "Orden 'm': modo proporcional (sigue la fuerza)",
          "puno -> " + std::to_string(a_puno) + " grados, reposo -> " + std::to_string(a_rep) + " grados");
  uint64_t min_dt = UINT64_MAX;
  for (size_t i = 1; i < sim::escrituras.size(); i++)
    if (sim::escrituras[i - 1].t_us > fin_setup) min_dt = std::min(min_dt, sim::escrituras[i].t_us - sim::escrituras[i - 1].t_us);
  char txt[80]; snprintf(txt, sizeof txt, "%zu escrituras; en el ciclo normal, la mas cercana a %.1f ms de la anterior", sim::escrituras.size(), min_dt / 1000.0);
  revisar(min_dt >= 9500, "Mueve un dedo por ciclo de 10 ms (reparte la corriente)", txt);
  printf("\n%s\n", fallas ? "HAY FALLAS" : "Todas las pruebas del sketch pasan");
  return fallas ? 1 : 0;
}
