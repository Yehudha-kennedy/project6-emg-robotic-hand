// EMG acquisition firmware V3 for ESP32S Dev Module / ESP32-D0WD-V3.
// Purpose: acquire two AD8232 channels and stream one timestamped D3 frame per pair.
// Fixed inputs: flexor OUT -> GPIO34 / ADC1_CH6; extensor OUT -> GPIO35 / ADC1_CH7.
// This sketch does not drive servos and does not read LO+/LO-.
// SAMPLE_RATE_HZ and the UART budget are design targets; measure them on hardware.
//
// D3 contract (unchanged):
// D3,seq,timestamp_us,emg1_raw,emg1_mV,emg2_raw,emg2_mV,channel_skew_us,deadline_misses,CRC16\n
#include <Arduino.h>
#include <esp_adc/adc_cali.h>
#include <esp_adc/adc_cali_scheme.h>
#include <esp_adc/adc_oneshot.h>
#include <esp_timer.h>
#include <inttypes.h>

constexpr uint8_t PIN_EMG_FLEXOR = 34;
constexpr uint8_t PIN_EMG_EXTENSOR = 35;
constexpr adc_channel_t ADC_CHANNEL_FLEXOR = ADC_CHANNEL_6;
constexpr adc_channel_t ADC_CHANNEL_EXTENSOR = ADC_CHANNEL_7;
constexpr uint32_t SAMPLE_RATE_HZ = 1000;
constexpr uint32_t SAMPLE_PERIOD_US = 1000000UL / SAMPLE_RATE_HZ;
constexpr uint32_t SERIAL_BAUD = 921600;
constexpr uint32_t SERIAL_BITS_PER_BYTE = 10;  // 8N1 framing
constexpr size_t MAX_D3_FRAME_BYTES = 84;      // includes CRC and LF; conservative bound
constexpr size_t FRAME_BUFFER_SIZE = 128;
constexpr uint16_t ADC_MAX_COUNT = 4095;

static_assert(MAX_D3_FRAME_BYTES * SERIAL_BITS_PER_BYTE * 1000000ULL <
                  static_cast<uint64_t>(SERIAL_BAUD) * SAMPLE_PERIOD_US,
              "A maximum D3 frame must fit inside one 1 kHz UART period");

adc_oneshot_unit_handle_t adc1_handle = nullptr;
adc_cali_handle_t adc1_calibration = nullptr;
uint32_t next_sample_deadline_us = 0;
uint32_t sample_sequence = 0;
uint32_t pending_deadline_misses = 0;
uint32_t total_deadline_misses = 0;

uint16_t crc16_ccitt_false(const char *data, size_t length) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < length; ++i) {
    crc ^= static_cast<uint16_t>(static_cast<uint8_t>(data[i])) << 8;
    for (uint8_t bit = 0; bit < 8; ++bit) {
      crc = (crc & 0x8000) ? static_cast<uint16_t>((crc << 1) ^ 0x1021)
                           : static_cast<uint16_t>(crc << 1);
    }
  }
  return crc;
}

void add_missed_frames(uint32_t count) {
  total_deadline_misses += count;
  if (UINT32_MAX - pending_deadline_misses < count) {
    pending_deadline_misses = UINT32_MAX;
  } else {
    pending_deadline_misses += count;
  }
}

void reject_current_sample() {
  ++sample_sequence;
  add_missed_frames(1);
}

void stop_on_setup_error(const char *operation, esp_err_t error) {
  Serial.printf("#EMG_ERROR,operation=%s,code=%s\n", operation, esp_err_to_name(error));
  Serial.flush();
  while (true) {
    delay(1000);
  }
}

void check_setup(esp_err_t result, const char *operation) {
  if (result != ESP_OK) {
    stop_on_setup_error(operation, result);
  }
}

void configure_adc() {
  const adc_oneshot_unit_init_cfg_t unit_config = {
      .unit_id = ADC_UNIT_1,
      .ulp_mode = ADC_ULP_MODE_DISABLE,
  };
  check_setup(adc_oneshot_new_unit(&unit_config, &adc1_handle), "adc_unit");

  const adc_oneshot_chan_cfg_t channel_config = {
      .atten = ADC_ATTEN_DB_12,
      .bitwidth = ADC_BITWIDTH_12,
  };
  check_setup(adc_oneshot_config_channel(adc1_handle, ADC_CHANNEL_FLEXOR, &channel_config), "adc_gpio34");
  check_setup(adc_oneshot_config_channel(adc1_handle, ADC_CHANNEL_EXTENSOR, &channel_config), "adc_gpio35");

  // Uses eFuse calibration where available; 1100 mV is the driver's fallback reference.
  const adc_cali_line_fitting_config_t calibration_config = {
      .unit_id = ADC_UNIT_1,
      .atten = ADC_ATTEN_DB_12,
      .bitwidth = ADC_BITWIDTH_12,
      .default_vref = 1100,
  };
  check_setup(adc_cali_create_scheme_line_fitting(&calibration_config, &adc1_calibration), "adc_calibration");
}

bool read_raw(adc_channel_t channel, int &raw) {
  return adc_oneshot_read(adc1_handle, channel, &raw) == ESP_OK &&
         raw >= 0 && raw <= ADC_MAX_COUNT;
}

bool convert_to_millivolts(int raw, int32_t &millivolts) {
  int calibrated = 0;
  if (adc_cali_raw_to_voltage(adc1_calibration, raw, &calibrated) != ESP_OK) {
    return false;
  }
  millivolts = static_cast<int32_t>(calibrated);
  return true;
}

void emit_sample() {
  const uint64_t timestamp_us = static_cast<uint64_t>(esp_timer_get_time());
  int raw_flexor = 0;
  int raw_extensor = 0;
  const uint64_t flexor_read_start_us = static_cast<uint64_t>(esp_timer_get_time());
  if (!read_raw(ADC_CHANNEL_FLEXOR, raw_flexor)) {
    reject_current_sample();
    return;
  }
  const uint64_t extensor_read_start_us = static_cast<uint64_t>(esp_timer_get_time());
  if (!read_raw(ADC_CHANNEL_EXTENSOR, raw_extensor)) {
    reject_current_sample();
    return;
  }

  int32_t flexor_mV = 0;
  int32_t extensor_mV = 0;
  if (!convert_to_millivolts(raw_flexor, flexor_mV) ||
      !convert_to_millivolts(raw_extensor, extensor_mV)) {
    reject_current_sample();
    return;
  }
  const uint32_t channel_skew_us = static_cast<uint32_t>(extensor_read_start_us - flexor_read_start_us);

  char payload[FRAME_BUFFER_SIZE];
  const int payload_length = snprintf(
      payload,
      sizeof(payload),
      "D3,%" PRIu32 ",%" PRIu64 ",%u,%" PRId32 ",%u,%" PRId32 ",%" PRIu32 ",%" PRIu32,
      sample_sequence,
      timestamp_us,
      static_cast<unsigned int>(raw_flexor),
      flexor_mV,
      static_cast<unsigned int>(raw_extensor),
      extensor_mV,
      channel_skew_us,
      pending_deadline_misses);
  if (payload_length <= 0 || static_cast<size_t>(payload_length) >= sizeof(payload)) {
    reject_current_sample();
    return;
  }

  const uint16_t checksum = crc16_ccitt_false(payload, static_cast<size_t>(payload_length));
  char frame[FRAME_BUFFER_SIZE];
  const int frame_length = snprintf(frame, sizeof(frame), "%s,%04X\n", payload, checksum);
  if (frame_length <= 0 || static_cast<size_t>(frame_length) > MAX_D3_FRAME_BYTES ||
      static_cast<size_t>(frame_length) >= sizeof(frame)) {
    reject_current_sample();
    return;
  }

  // Queue the complete line only if it fits now; avoid waiting on a congested UART.
  if (Serial.availableForWrite() < frame_length) {
    reject_current_sample();
    return;
  }
  const size_t written = Serial.write(reinterpret_cast<const uint8_t *>(frame), static_cast<size_t>(frame_length));
  if (written != static_cast<size_t>(frame_length)) {
    reject_current_sample();
    return;
  }

  ++sample_sequence;
  pending_deadline_misses = 0;
}

void setup() {
  Serial.begin(SERIAL_BAUD, SERIAL_8N1);
  configure_adc();

  Serial.printf("#EMG_V3,fs_target_hz=%" PRIu32 ",adc_bits=12,adc=oneshot_calibrated,flexor_gpio=%u,extensor_gpio=%u,baud=%" PRIu32 ",frame_bytes_max=%u\n",
                SAMPLE_RATE_HZ,
                static_cast<unsigned int>(PIN_EMG_FLEXOR),
                static_cast<unsigned int>(PIN_EMG_EXTENSOR),
                SERIAL_BAUD,
                static_cast<unsigned int>(MAX_D3_FRAME_BYTES));
  next_sample_deadline_us = micros() + SAMPLE_PERIOD_US;
}

void loop() {
  const uint32_t now_us = micros();
  const int32_t until_deadline = static_cast<int32_t>(now_us - next_sample_deadline_us);
  if (until_deadline < 0) {
    return;
  }

  const uint32_t lateness_us = static_cast<uint32_t>(until_deadline);
  const uint32_t missed_intervals = lateness_us / SAMPLE_PERIOD_US;
  add_missed_frames(missed_intervals);
  next_sample_deadline_us += (missed_intervals + 1) * SAMPLE_PERIOD_US;
  emit_sample();
}
