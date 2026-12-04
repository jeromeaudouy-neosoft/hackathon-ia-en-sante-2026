/**
 * Alarme locale au chevet (ajout hackathon, 3 déc. 2026) — n'existe pas dans RuView d'origine.
 *
 * Une LED et un buzzer branchés sur la carte, pilotés par le PC :
 *   GET http://<carte>:8032/alarme?niveau=N[&led=B][&inv=1]
 *     niveau 0 : calme       -> LED éteinte, buzzer muet
 *     niveau 1 : pré-alarme  -> LED allumée fixe
 *     niveau 2 : alarme      -> LED clignotante + buzzer (deux bips par seconde)
 *     led=B    : numéro de la broche où la LED externe est branchée (9 par défaut).
 *                Modifiable sans réinstaller le programme ; seules les broches libres sont acceptées.
 *     inv=1    : buzzer « actif à l'état bas » (certains modules à 3 broches)
 *
 *     rvb=RRVVBB : couleur de la LED de couleur intégrée à la carte (hexadécimal, 000000 = éteinte)
 *     brvb=48|38 : broche de cette LED (48 sur la Freenove ; 38 sur certaines autres cartes)
 *
 * LED de couleur (ajout du 4 déc.) : au démarrage, chaque carte prend la couleur de sa courbe dans la page
 * de test — carte 1 verte, carte 2 rose, carte 3 jaune — pour reconnaître les cartes d'un coup d'œil.
 *
 * La LED bleue intégrée à la carte (broche 2) suit toujours la LED externe, en secours.
 * La réponse donne la tension réellement lue sur chaque broche (1 = haute), pour diagnostiquer le câblage.
 *
 * Sécurité : sans nouvel ordre pendant 5 s, tout s'éteint. Le PC renvoie donc
 * l'état chaque seconde ; si le PC ou le réseau lâche, le buzzer ne reste pas bloqué.
 */
#include "alarme_locale.h"

#include <stdlib.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/rmt_tx.h"
#include "driver/rmt_encoder.h"
#include "csi_collector.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define ALARME_LED_DEFAUT    9            /* LED externe : broche réellement câblée par l'équipe */
#define ALARME_LED2_GPIO     2            /* LED bleue intégrée à la carte Freenove (secours) */
#define ALARME_BUZZER_GPIO   3
#define ALARME_TIMEOUT_US    (5 * 1000000LL)
#define BUZZER_FREQ_HZ       2700
#define BUZZER_DUTY_MAX      1023         /* résolution 10 bits */

static const char *TAG = "alarme";

/* Broches acceptées pour la LED externe sur ESP32-S3 : ni le buzzer (3), ni les broches de démarrage
 * (0, 45, 46), ni l'USB (19, 20), ni la mémoire (26 à 37), ni la console (43, 44), ni la LED RVB (48). */
static const int s_broches_ok[] = { 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 38, 39, 40, 41, 42, 47 };

static volatile int s_niveau = 0;
static volatile int s_inverse = 0;
static volatile int s_led_gpio = ALARME_LED_DEFAUT;
static volatile int64_t s_dernier_ordre_us = 0;
static bool s_pret = false;

static bool broche_ok(int b)
{
    for (size_t i = 0; i < sizeof(s_broches_ok) / sizeof(s_broches_ok[0]); i++) {
        if (s_broches_ok[i] == b) return true;
    }
    return false;
}

static void broche_en_sortie(int b)
{
    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << b,
        .mode = GPIO_MODE_INPUT_OUTPUT,     /* sortie + relecture de la tension réelle */
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&cfg);
    gpio_set_level(b, 0);
}

/* ---- LED de couleur intégrée (type WS2812, un seul fil de données) ---- */
#define RVB_GPIO_DEFAUT 48
static rmt_channel_handle_t s_rvb_canal = NULL;
static rmt_encoder_handle_t s_rvb_codeur = NULL;
static volatile uint32_t s_rvb = 0;            /* couleur voulue, 0xRRVVBB */
static volatile int s_rvb_gpio = RVB_GPIO_DEFAUT;
static volatile int s_rvb_gpio_voulu = RVB_GPIO_DEFAUT;
static uint8_t s_rvb_trame[3];                 /* ordre attendu par la LED : vert, rouge, bleu */

static esp_err_t rvb_ouvre(int gpio)
{
    rmt_tx_channel_config_t cfg = {
        .gpio_num = gpio,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000,     /* pas de 0,1 microseconde */
        .mem_block_symbols = 64,
        .trans_queue_depth = 1,
    };
    esp_err_t err = rmt_new_tx_channel(&cfg, &s_rvb_canal);
    if (err != ESP_OK) { s_rvb_canal = NULL; return err; }
    if (s_rvb_codeur == NULL) {
        rmt_bytes_encoder_config_t codeur = {
            .bit0 = { .level0 = 1, .duration0 = 3, .level1 = 0, .duration1 = 9 },   /* 0 : 0,3 µs haut, 0,9 µs bas */
            .bit1 = { .level0 = 1, .duration0 = 9, .level1 = 0, .duration1 = 3 },   /* 1 : 0,9 µs haut, 0,3 µs bas */
            .flags.msb_first = 1,
        };
        err = rmt_new_bytes_encoder(&codeur, &s_rvb_codeur);
        if (err != ESP_OK) { s_rvb_codeur = NULL; return err; }
    }
    s_rvb_gpio = gpio;
    return rmt_enable(s_rvb_canal);
}

/* Appelée seulement depuis la tâche d'alarme : un seul envoi à la fois. */
static void rvb_affiche(void)
{
    if (s_rvb_gpio_voulu != s_rvb_gpio && s_rvb_canal != NULL) {      /* changement de broche demandé */
        rmt_disable(s_rvb_canal);
        rmt_del_channel(s_rvb_canal);
        s_rvb_canal = NULL;
        esp_err_t err = rvb_ouvre(s_rvb_gpio_voulu);
        ESP_LOGI(TAG, "LED de couleur : broche %d : %s", (int)s_rvb_gpio_voulu, esp_err_to_name(err));
    }
    if (s_rvb_canal == NULL || s_rvb_codeur == NULL) return;
    uint32_t c = s_rvb;
    s_rvb_trame[0] = (c >> 8) & 0xFF;
    s_rvb_trame[1] = (c >> 16) & 0xFF;
    s_rvb_trame[2] = c & 0xFF;
    rmt_transmit_config_t tx = { .loop_count = 0 };
    if (rmt_transmit(s_rvb_canal, s_rvb_codeur, s_rvb_trame, sizeof(s_rvb_trame), &tx) == ESP_OK) {
        rmt_tx_wait_all_done(s_rvb_canal, 50);
    }
}

static void led_set(int allumee)
{
    gpio_set_level(s_led_gpio, allumee);
    gpio_set_level(ALARME_LED2_GPIO, allumee);
}

static void buzzer(bool sonne)
{
    uint32_t repos = s_inverse ? BUZZER_DUTY_MAX : 0;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1, sonne ? (BUZZER_DUTY_MAX / 2) : repos);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1);
}

static void alarme_task(void *arg)
{
    (void)arg;
    int phase = 0;
    uint32_t rvb_affichee = 0xFFFFFFFF;
    for (;;) {
        int n = s_niveau;
        if (n != 0 && (esp_timer_get_time() - s_dernier_ordre_us) > ALARME_TIMEOUT_US) {
            ESP_LOGW(TAG, "plus d'ordre depuis 5 s : extinction");
            s_niveau = 0;
            n = 0;
        }
        phase = (phase + 1) % 8;            /* pas de 125 ms, cycle d'une seconde */
        if (phase == 0 || s_rvb != rvb_affichee || s_rvb_gpio_voulu != s_rvb_gpio) {
            rvb_affichee = s_rvb;
            rvb_affiche();
        }
        if (n <= 0) {
            led_set(0);
            buzzer(false);
        } else if (n == 1) {
            led_set(1);
            buzzer(false);
        } else {
            led_set(phase % 2);
            buzzer(((phase / 2) % 2) == 0);
        }
        vTaskDelay(pdMS_TO_TICKS(125));
    }
}

static esp_err_t alarme_handler(httpd_req_t *req)
{
    char query[128] = {0};
    char val[8] = {0};
    int niveau = -1;

    if (httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK) {
        if (httpd_query_key_value(query, "niveau", val, sizeof(val)) == ESP_OK) {
            niveau = atoi(val);
        }
        if (httpd_query_key_value(query, "inv", val, sizeof(val)) == ESP_OK) {
            s_inverse = atoi(val) ? 1 : 0;
        }
        if (httpd_query_key_value(query, "led", val, sizeof(val)) == ESP_OK) {
            int b = atoi(val);
            if (b != s_led_gpio && broche_ok(b)) {
                int ancienne = s_led_gpio;
                broche_en_sortie(b);
                s_led_gpio = b;
                gpio_set_level(ancienne, 0);
                gpio_set_direction(ancienne, GPIO_MODE_INPUT);   /* on libère l'ancienne broche */
                ESP_LOGI(TAG, "LED externe : broche %d -> %d", ancienne, b);
            }
        }
    }
    if (query[0] != 0) {
        if (httpd_query_key_value(query, "rvb", val, sizeof(val)) == ESP_OK) {
            s_rvb = (uint32_t)strtoul(val, NULL, 16) & 0xFFFFFF;
        }
        if (httpd_query_key_value(query, "brvb", val, sizeof(val)) == ESP_OK) {
            int b = atoi(val);
            if (b == 48 || b == 38) s_rvb_gpio_voulu = b;
        }
    }
    if (niveau >= 0 && niveau <= 2) {
        if (niveau != s_niveau) {
            ESP_LOGI(TAG, "niveau %d -> %d", s_niveau, niveau);
        }
        s_niveau = niveau;
        s_dernier_ordre_us = esp_timer_get_time();
    }

    char rep[192];
    int len = snprintf(rep, sizeof(rep), "{\"niveau\":%d,\"inv\":%d,\"led\":%d,\"led_lue\":%d,\"led2_lue\":%d,\"rvb\":\"%06lx\",\"brvb\":%d,\"carte\":%d}",
                       s_niveau, s_inverse, s_led_gpio, gpio_get_level(s_led_gpio), gpio_get_level(ALARME_LED2_GPIO),
                       (unsigned long)s_rvb, (int)s_rvb_gpio, (int)csi_collector_get_node_id());
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    return httpd_resp_send(req, rep, len);
}

esp_err_t alarme_locale_register(httpd_handle_t server)
{
    if (!s_pret) {
        broche_en_sortie(s_led_gpio);
        broche_en_sortie(ALARME_LED2_GPIO);

        ledc_timer_config_t timer = {
            .speed_mode = LEDC_LOW_SPEED_MODE,
            .duty_resolution = LEDC_TIMER_10_BIT,
            .timer_num = LEDC_TIMER_1,
            .freq_hz = BUZZER_FREQ_HZ,
            .clk_cfg = LEDC_AUTO_CLK,
        };
        esp_err_t err = ledc_timer_config(&timer);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "minuterie du buzzer : %s", esp_err_to_name(err));
            return err;
        }
        ledc_channel_config_t canal = {
            .gpio_num = ALARME_BUZZER_GPIO,
            .speed_mode = LEDC_LOW_SPEED_MODE,
            .channel = LEDC_CHANNEL_1,
            .timer_sel = LEDC_TIMER_1,
            .duty = 0,
            .hpoint = 0,
        };
        err = ledc_channel_config(&canal);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "canal du buzzer : %s", esp_err_to_name(err));
            return err;
        }
        /* Couleur d'identité, peu lumineuse : la même que la courbe de la carte dans la page de test. */
        switch (csi_collector_get_node_id()) {
            case 1:  s_rvb = 0x003C00; break;      /* vert */
            case 2:  s_rvb = 0x48002A; break;      /* rose */
            case 3:  s_rvb = 0x3C2C00; break;      /* jaune */
            default: s_rvb = 0x000030; break;      /* bleu */
        }
        esp_err_t rvb_err = rvb_ouvre(RVB_GPIO_DEFAUT);
        ESP_LOGI(TAG, "LED de couleur sur GPIO %d : %s (couleur %06lx)", RVB_GPIO_DEFAUT, esp_err_to_name(rvb_err), (unsigned long)s_rvb);
        xTaskCreate(alarme_task, "alarme", 4096, NULL, 3, NULL);
        s_pret = true;
        ESP_LOGI(TAG, "alarme locale prête : LED sur GPIO %d (+ LED intégrée GPIO %d), buzzer sur GPIO %d",
                 s_led_gpio, ALARME_LED2_GPIO, ALARME_BUZZER_GPIO);
    }

    if (server == NULL) {
        ESP_LOGW(TAG, "pas de serveur HTTP : LED et buzzer non pilotables à distance");
        return ESP_ERR_INVALID_STATE;
    }
    httpd_uri_t uri = {
        .uri = "/alarme",
        .method = HTTP_GET,
        .handler = alarme_handler,
        .user_ctx = NULL,
    };
    esp_err_t err = httpd_register_uri_handler(server, &uri);
    ESP_LOGI(TAG, "GET /alarme?niveau=0|1|2 : %s", esp_err_to_name(err));
    return err;
}
