/**
 * Alarme locale au chevet (ajout hackathon) : LED de pré-alarme et buzzer d'alarme
 * pilotés par GET /alarme?niveau=0|1|2 sur le serveur HTTP de la carte (port 8032).
 */
#pragma once

#include "esp_err.h"
#include "esp_http_server.h"

/** Prépare la LED et le buzzer, puis ajoute la commande /alarme au serveur (peut être NULL). */
esp_err_t alarme_locale_register(httpd_handle_t server);
