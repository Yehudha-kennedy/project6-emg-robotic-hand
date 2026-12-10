// reproducir.cpp - Pasa una grabacion real (emg_dual_*.csv de OWO.py) por el MISMO control del ESP32
// (control_emg.h), muestra por muestra a 1000 Hz, y mide como se habria comportado la mano.
//
// Calibracion (como hace el firmware): reposo = segundos 2 a 7 de la calibracion de la grabacion;
// MVC del puno y de la apertura = percentil 90 de la envolvente (0.5 a 3 s) de los 2 primeros punos y
// las 2 primeras aperturas. Esos 4 intentos no se usan para evaluar.
//
// Para medir si cada puno cierra y cada apertura abre, antes de cada intento se pone la mano en la posicion
// contraria (abierta antes de un puno, cerrada antes de una apertura); --sin_forzar lo desactiva.
//
// Uso:  ./reproducir grabacion.csv [--modo dos|prop] [--traza traza.csv] [--mav] [--sin_forzar] [clave=valor ...]
// Salida: una linea JSON con las metricas (la usa evaluar_control.py).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include "control_emg.h"

struct Intento { std::string clase; int k0, k1; };     // pasos de 10 ms: inicio y fin del movimiento

static bool poner(emg::Config &c, const std::string &kv) {
  size_t p = kv.find('=');
  if (p == std::string::npos) return false;
  std::string k = kv.substr(0, p); float v = atof(kv.c_str() + p + 1);
  if (k == "ventana_ms") c.ventana_ms = (int)v;
  else if (k == "k_sd") c.k_sd = v;
  else if (k == "umbral_min") c.umbral_min = v;
  else if (k == "frac_cierre") c.frac_cierre = v;
  else if (k == "frac_apertura") c.frac_apertura = v;
  else if (k == "margen_dir") c.margen_dir = v;
  else if (k == "deb_cierre_ms") c.deb_cierre_ms = (int)v;
  else if (k == "deb_apertura_ms") c.deb_apertura_ms = (int)v;
  else if (k == "refractario_ms") c.refractario_ms = (int)v;
  else if (k == "reposo_orden_ms") c.reposo_orden_ms = (int)v;
  else if (k == "tau_adapt_s") c.tau_adapt_s = v;
  else if (k == "act_lleno") c.act_lleno = v;
  else if (k == "veto_extensor") c.veto_extensor = v != 0;
  else return false;
  return true;
}

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "uso: %s grabacion.csv [--modo dos|prop] [--traza t.csv] [--mav] [clave=valor]\n", argv[0]); return 2; }
  emg::Config cfg; bool prop = false, forzar_pos = true; std::string traza;
  for (int i = 2; i < argc; i++) {
    std::string a = argv[i];
    if (a == "--modo" && i + 1 < argc) prop = std::string(argv[++i]) == "prop";
    else if (a == "--traza" && i + 1 < argc) traza = argv[++i];
    else if (a == "--mav") cfg.usar_rms = false;
    else if (a == "--sin_forzar") forzar_pos = false;
    else if (!poner(cfg, a)) { fprintf(stderr, "parametro desconocido: %s\n", a.c_str()); return 2; }
  }
  // ---------- leer la grabacion
  std::ifstream f(argv[1]);
  if (!f) { fprintf(stderr, "no se pudo abrir %s\n", argv[1]); return 2; }
  std::string linea; std::getline(f, linea);
  if (linea.find("flexores_mV") == std::string::npos || linea.find("fase") == std::string::npos) {
    fprintf(stderr, "%s: no tiene el formato de dos sensores de OWO.py\n", argv[1]); return 2;
  }
  std::vector<float> m0, m1; std::vector<int> rep; std::vector<char> fase; std::vector<std::string> etq;
  while (std::getline(f, linea)) {
    std::stringstream ss(linea); std::string c[8]; int n = 0;
    while (n < 8 && std::getline(ss, c[n], ',')) n++;
    if (n < 8) continue;
    m0.push_back(atof(c[1].c_str())); m1.push_back(atof(c[2].c_str()));
    etq.push_back(c[3]); rep.push_back(atoi(c[5].c_str())); fase.push_back(c[6].empty() ? '?' : c[6][0]);
  }
  const int N = (int)m0.size(), K = N / 10;
  // ---------- intentos, reposos y calibracion (en pasos de 10 ms)
  std::map<int, Intento> mov; std::map<int, std::pair<int, int>> rep_rango;
  int cal0 = -1;
  for (int i = 0; i < N; i++) {
    int k = i / 10;
    if (fase[i] == 'c' && cal0 < 0) cal0 = k;
    if (fase[i] == 'm' && rep[i] > 0) {
      auto it = mov.find(rep[i]);
      if (it == mov.end()) mov[rep[i]] = {etq[i], k, k}; else it->second.k1 = k;
    }
    if (fase[i] == 'r' && rep[i] > 0) {
      auto it = rep_rango.find(rep[i]);
      if (it == rep_rango.end()) rep_rango[rep[i]] = {k, k}; else it->second.second = k;
    }
  }
  if (cal0 < 0) cal0 = 0;
  // ---------- pasada 1: envolventes (mismo codigo del ESP32) para calibrar
  emg::Canal ca[2]; ca[0].iniciar(cfg.ventana_ms, m0[0]); ca[1].iniciar(cfg.ventana_ms, m1[0]);
  std::vector<float> e0(K), e1(K);
  for (int i = 0; i < K * 10; i++) {
    ca[0].muestra(m0[i], cfg); ca[1].muestra(m1[i], cfg);
    if (i % 10 == 9) { e0[i / 10] = ca[0].envolvente(cfg.usar_rms); e1[i / 10] = ca[1].envolvente(cfg.usar_rms); }
  }
  std::vector<float> tmp(1000), v(1000);
  float base[2], sd[2], puno[2] = {0, 0}, abre[2] = {0, 0};
  {
    int a = cal0 + 200, b = std::min(cal0 + 700, K);
    for (int c = 0; c < 2; c++) {
      std::vector<float> &e = c ? e1 : e0; int n = 0;
      for (int k = a; k < b; k++) v[n++] = e[k];
      emg::estadisticas_reposo(v.data(), n, tmp.data(), base[c], sd[c]);
    }
  }
  // Niveles de una pareja de calibracion: los punos y aperturas numero "desde" y "desde+1"
  std::vector<int> usados; int intento_cal = 0;
  auto niveles = [&](int desde, float pu[2], float ab[2], std::vector<int> &us) {
    int np = 0, na = 0; pu[0] = pu[1] = ab[0] = ab[1] = 0; us.clear();
    for (auto &kv : mov) {
      const Intento &t = kv.second; bool p = t.clase == "puno", o = t.clase == "extension";
      if (!p && !o) continue;
      int &cuenta = p ? np : na;
      if (cuenta < desde || cuenta >= desde + 2) { cuenta++; continue; }
      cuenta++; us.push_back(kv.first);
      for (int c = 0; c < 2; c++) {
        std::vector<float> &e = c ? e1 : e0; int n = 0;
        for (int k = t.k0 + 50; k < t.k0 + 300 && k < K; k++) v[n++] = e[k];
        float nivel = emg::nivel_contraccion(v.data(), n, tmp.data());
        if (p) pu[c] += nivel / 2; else ab[c] += nivel / 2;
      }
    }
  };
  // ---------- pasada 2: el control completo
  emg::Control ctl; ctl.cfg = cfg; ctl.iniciar(m0[0], m1[0]);
  for (int i = 0; i < (cal0 + 700) * 10 && i < N; i++) ctl.muestra(m0[i], m1[i]);   // llena filtros y ventana
  // Como el firmware: si la calibracion sale no valida, se repite (aqui, con la siguiente pareja de intentos)
  for (intento_cal = 0; intento_cal < 3; intento_cal++) {
    niveles(intento_cal, puno, abre, usados);
    ctl.calibrar(base, sd, puno, abre);
    if (ctl.cal.valida) break;
  }
  if (!ctl.cal.valida) intento_cal = 2;
  if (prop) ctl.cambiar_modo(emg::PROPORCIONAL);
  std::vector<int> estado(K, 0), orden_en(K, 0); std::vector<float> cierre(K, 0);
  std::map<int, int> forzar;   // paso -> posicion forzada (solo modo dos canales, para medir la posicion final)
  if (!prop && forzar_pos) for (auto &kv : mov) {
    if (std::find(usados.begin(), usados.end(), kv.first) != usados.end()) continue;
    if (kv.second.clase == "puno") forzar[kv.second.k0] = 0;
    if (kv.second.clase == "extension") forzar[kv.second.k0] = 1;
  }
  FILE *ft = traza.empty() ? nullptr : fopen(traza.c_str(), "w");
  if (ft) fprintf(ft, "t_s,env_flex,env_ext,act_flex,act_ext,umbral_flex,umbral_ext,umbral_cierre,umbral_apertura,patron,patron_medio,patron_margen,estado,orden,cierre\n");
  uint32_t ordenes_antes = ctl.n_ordenes; int paradas = 0, timeouts = 0; int estado_prev = ctl.estado;
  std::map<int, int> motivos;
  for (int k = cal0 + 700; k < K; k++) {
    for (int i = k * 10; i < k * 10 + 10; i++) ctl.muestra(m0[i], m1[i]);
    auto it = forzar.find(k); if (it != forzar.end()) ctl.fijar_cierre((float)it->second);
    ctl.paso(false, 0);
    estado[k] = ctl.estado; cierre[k] = ctl.cierre;
    if (ctl.n_ordenes != ordenes_antes) { orden_en[k] = ctl.orden; ordenes_antes = ctl.n_ordenes; }
    if (ctl.estado == emg::PARADA && estado_prev != emg::PARADA) { paradas++; motivos[ctl.motivo]++; }
    if (ctl.estado == emg::TIEMPO_LIMITE && estado_prev != emg::TIEMPO_LIMITE) timeouts++;
    estado_prev = ctl.estado;
    if (ft)
      fprintf(ft, "%.2f,%.2f,%.2f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.3f\n", k * 0.01, ctl.env[ctl.cal.ic], ctl.env[ctl.cal.io],
              ctl.af, ctl.ae, ctl.on_f, ctl.on_e, ctl.uc, ctl.uo, ctl.dir, ctl.dir_medio, ctl.dir_margen, ctl.estado, orden_en[k], ctl.cierre);
  }
  if (ft) fclose(ft);
  // ---------- metricas
  int p_ok = 0, p_n = 0, a_ok = 0, a_n = 0, p_fin = 0, a_fin = 0, d_c = 0, d_a = 0, d_n = 0, cc_trials = 0;
  int prop_p_ok = 0, prop_a_mal = 0, prop_d = 0; std::vector<float> lat, lat_a;
  for (auto &kv : mov) {
    if (std::find(usados.begin(), usados.end(), kv.first) != usados.end()) continue;
    const Intento &t = kv.second; int w1 = std::min(t.k0 + 350, K);
    bool hay_c = false, hay_a = false, cc = false; int primera = -1; float cmax = 0;
    for (int k = t.k0; k < w1; k++) {
      if (orden_en[k] == 1) { hay_c = true; if (primera < 0) primera = k; }
      if (orden_en[k] == -1) { hay_a = true; if (primera < 0) primera = k; }
      if (estado[k] == emg::COCONTRACCION) cc = true;
      cmax = std::max(cmax, cierre[k]);
    }
    int kfin = std::min(t.k1 + 50, K - 1);
    if (t.clase == "puno") {
      p_n++; if (hay_c && !hay_a) { p_ok++; lat.push_back((primera - t.k0) * 10.0f); }
      if (cierre[kfin] >= 0.9f) p_fin++;
      if (cmax >= 0.9f) prop_p_ok++;
    } else if (t.clase == "extension") {
      a_n++; if (hay_a && !hay_c) { a_ok++; lat_a.push_back((primera - t.k0) * 10.0f); }
      if (cierre[kfin] <= 0.1f) a_fin++;
      if (cmax >= 0.3f) prop_a_mal++;
    } else {
      d_n++; if (hay_c) d_c++; if (hay_a) d_a++; if (cmax >= 0.3f) prop_d++;
    }
    if (cc) cc_trials++;
  }
  int falsas = 0, cambios = 0, rep_ticks = 0, prop_falsas = 0;
  for (auto &kv : rep_rango) {
    int a = kv.second.first + 100, b = kv.second.second;
    bool en_episodio = a > 0 && a - 1 < K && cierre[a - 1] >= 0.3f;   // no cuenta lo que ya venia del intento anterior
    for (int k = a; k <= b && k < K; k++) {
      rep_ticks++;
      if (orden_en[k] != 0) { falsas++; if (k > 0 && ((orden_en[k] == 1 && cierre[k - 1] < 0.5f) || (orden_en[k] == -1 && cierre[k - 1] >= 0.5f))) cambios++; }
      bool sobre = cierre[k] >= 0.3f;
      if (sobre && !en_episodio) prop_falsas++;
      en_episodio = sobre;
    }
  }
  std::sort(lat.begin(), lat.end()); std::sort(lat_a.begin(), lat_a.end());
  float lat_med = lat.empty() ? -1 : lat[lat.size() / 2], lat_a_med = lat_a.empty() ? -1 : lat_a[lat_a.size() / 2];
  const char *nom = strrchr(argv[1], '/'); nom = nom ? nom + 1 : argv[1];
  std::string mot;
  for (auto &kv : motivos) { if (!mot.empty()) mot += "; "; mot += emg::nombre_motivo(kv.first); }
  printf("{\"grabacion\":\"%s\",\"modo\":\"%s\",\"calibracion_valida\":%s,\"problema\":\"%s\",\"sensor_cierra\":%d,"
         "\"umbral_flex\":%.3f,\"umbral_ext\":%.3f,\"umbral_cierre\":%.3f,\"umbral_apertura\":%.3f,\"patron_puno\":%.3f,\"patron_apertura\":%.3f,"
         "\"calibraciones\":%d,\"punos_ok\":%d,\"punos\":%d,\"aperturas_ok\":%d,\"aperturas\":%d,\"punos_cerrada_al_final\":%d,\"aperturas_abierta_al_final\":%d,"
         "\"dedos\":%d,\"dedos_cierran\":%d,\"dedos_abren\":%d,\"intentos_con_cocontraccion\":%d,\"latencia_puno_ms\":%.0f,\"latencia_apertura_ms\":%.0f,"
         "\"ordenes_en_reposo\":%d,\"cambios_en_reposo\":%d,\"minutos_reposo\":%.2f,\"paradas\":%d,\"timeouts\":%d,"
         "\"prop_punos_cierran\":%d,\"prop_aperturas_cierran\":%d,\"prop_dedos_cierran\":%d,\"prop_episodios_reposo\":%d,\"motivos_parada\":\"%s\"}\n",
         nom, prop ? "proporcional" : "dos_canales", ctl.cal.valida ? "true" : "false", ctl.cal.problema, ctl.cal.ic,
         ctl.on_f, ctl.on_e, ctl.uc, ctl.uo, ctl.dir_medio + ctl.dir_margen / ctl.cfg.margen_dir, ctl.dir_medio - ctl.dir_margen / ctl.cfg.margen_dir,
         intento_cal + 1, p_ok, p_n, a_ok, a_n, p_fin, a_fin, d_n, d_c, d_a, cc_trials, lat_med, lat_a_med, falsas, cambios, rep_ticks / 6000.0, paradas, timeouts,
         prop_p_ok, prop_a_mal, prop_d, prop_falsas, mot.c_str());
  return 0;
}
