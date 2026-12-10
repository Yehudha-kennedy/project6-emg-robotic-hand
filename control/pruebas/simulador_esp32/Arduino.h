// Arduino.h falso para compilar y probar mano_emg_control.ino en la PC (no es el nucleo real del ESP32).
// El tiempo es simulado: avanza con delay/delayMicroseconds y con cada lectura del ADC.
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdarg>
#include <cmath>
#include <cstdlib>
#include <string>
#include <deque>
#include <functional>
#define HIGH 1
#define LOW 0
#define INPUT 0
#define INPUT_PULLUP 2
#define INPUT_PULLDOWN 3
#define ADC_11db 3
namespace sim {
  extern uint64_t t_us;                                   // reloj simulado
  extern std::function<float(int pin, uint64_t t_us)> adc; // senal de cada pin (mV)
  extern std::function<int(int pin, uint64_t t_us)> digital;
  extern std::deque<char> entrada;                         // lo que "escribe" la persona en el Monitor Serie
  extern std::function<void(const std::string &)> al_imprimir;
}
inline uint32_t micros() { return (uint32_t)sim::t_us; }
inline uint32_t millis() { return (uint32_t)(sim::t_us / 1000); }
inline void delayMicroseconds(uint32_t us) { sim::t_us += us; }
inline void delay(uint32_t ms) { sim::t_us += (uint64_t)ms * 1000; }
inline void pinMode(int, int) {}
inline int digitalRead(int pin) { return sim::digital(pin, sim::t_us); }
inline void analogReadResolution(int) {}
inline void analogSetPinAttenuation(int, int) {}
inline uint32_t analogReadMilliVolts(int pin) {
  sim::t_us += 40;                                         // una conversion tarda unos 40 us
  float v = sim::adc(pin, sim::t_us);
  if (v < 0) v = 0; if (v > 3300) v = 3300;
  return (uint32_t)lroundf(v);
}
struct SerialFalso {
  void begin(long) {}
  int available() { return (int)sim::entrada.size(); }
  int read() { if (sim::entrada.empty()) return -1; char c = sim::entrada.front(); sim::entrada.pop_front(); return c; }
  void printf(const char *f, ...) { char b[512]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a); sim::al_imprimir(b); }
  void println(const char *s) { sim::al_imprimir(std::string(s) + "\n"); }
};
extern SerialFalso Serial;
