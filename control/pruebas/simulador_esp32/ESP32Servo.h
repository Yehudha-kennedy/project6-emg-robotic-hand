// ESP32Servo.h falso: registra cada angulo escrito y si el servo esta conectado.
#pragma once
#include <vector>
#include <cstdint>
namespace sim { struct Escritura { uint64_t t_us; int pin; int angulo; }; extern std::vector<Escritura> escrituras; extern int conectados; }
struct ESP32PWM { static void allocateTimer(int) {} };
class Servo {
  int pin_ = -1; bool unido_ = false;
 public:
  void setPeriodHertz(int) {}
  void attach(int pin, int, int) { pin_ = pin; if (!unido_) sim::conectados++; unido_ = true; }
  void detach() { if (unido_) sim::conectados--; unido_ = false; }
  void write(int a);
};
