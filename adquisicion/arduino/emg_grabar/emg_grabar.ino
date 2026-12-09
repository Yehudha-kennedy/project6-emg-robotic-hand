// Adquisicion EMG de dos canales
// ESP32 + 2 modulos AD8232

// Sensor 1: Flexores   -> GPIO34
// Sensor 2: Extensores -> GPIO35
// Alimentacion: 3.3V
// GND comun
// LO+, LO- y SDN sin conectar

const bool DOS_CANALES = true;

const int PIN_FLEX = 34;
const int PIN_EXT  = 35;

const uint32_t BAUD = 921600;
const uint32_t FS = 1000;
const uint32_t INTERVALO = 1000000 / FS;

uint32_t siguienteMuestra;
uint32_t tiempoInicio;

void setup() {

  Serial.begin(BAUD);

  analogReadResolution(12);

  analogSetPinAttenuation(PIN_FLEX, ADC_11db);
  analogSetPinAttenuation(PIN_EXT, ADC_11db);

  // Estabilizacion inicial
  delay(2000);

  tiempoInicio = micros();
  siguienteMuestra = tiempoInicio;
}

void loop() {

  uint32_t ahora = micros();

  if ((int32_t)(ahora - siguienteMuestra) < 0) {
    return;
  }

  siguienteMuestra += INTERVALO;

  // Evitar acumulacion de muestras atrasadas
  if ((int32_t)(ahora - siguienteMuestra) >= 0) {
    siguienteMuestra = ahora + INTERVALO;
  }

  // Adquisicion del canal de flexores
  uint32_t flex = analogReadMilliVolts(PIN_FLEX);

  // Adquisicion del canal de extensores
  uint32_t ext = 0;

  if (DOS_CANALES) {
    ext = analogReadMilliVolts(PIN_EXT);
  }

  // Tiempo relativo en milisegundos
  uint32_t t_ms = (ahora - tiempoInicio) / 1000;

  // Envio de datos
  Serial.print(t_ms);
  Serial.print(',');
  Serial.print(flex);

  if (DOS_CANALES) {
    Serial.print(',');
    Serial.print(ext);
  }

  Serial.println();
}