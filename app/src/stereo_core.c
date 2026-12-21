/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/eeprom.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/crc.h>
#include <marine_stereo/drivers/bm83.h>
#include <marine_stereo/drivers/pcm1862.h>
#include <marine_stereo/drivers/pcm5102a.h>
#include <marine_stereo/drivers/tas6584.h>
#include <marine_stereo/drivers/tef6686.h>
#include <marine_stereo/stereo_core.h>

LOG_MODULE_REGISTER(stereo_core, CONFIG_LOG_DEFAULT_LEVEL);

struct fram_record {
	uint32_t magic;
	uint16_t version;
	uint8_t power_on;
	uint8_t source;
	uint8_t zone_vol[STEREO_NUM_ZONES];
	uint8_t zone_limit[STEREO_NUM_ZONES];
	uint8_t global_mute;
	int8_t aux_gain_db;
	uint16_t reserved;
	uint32_t fm_freq_khz;
	uint32_t crc32;
} __packed;

#define VBAT_FLOOR_FALL_MV        6600U
#define VBAT_FLOOR_RISE_MV        6900U
#define VBAT_DROOP_TRIP_PCT       80U
#define VBAT_DROOP_RECOV_PCT      95U
#define VBAT_RECOV_STABLE_SAMPLES 3U

static struct k_mutex g_lock;
static struct stereo_state g_state;
static struct n2k_ctx *g_n2k;
static uint32_t g_vbat_env_mv;
static uint8_t g_vbat_recover_cnt;

static const struct device *const dev_fram = DEVICE_DT_GET(DT_ALIAS(eeprom_0));
static const struct device *const dev_amp = DEVICE_DT_GET(DT_NODELABEL(tas6584));
static const struct device *const dev_adc = DEVICE_DT_GET(DT_NODELABEL(pcm1862));
static const struct device *const dev_fm = DEVICE_DT_GET(DT_NODELABEL(tef6686));
static const struct device *const dev_dac = DEVICE_DT_GET(DT_NODELABEL(pcm5102a_dac));
static const struct device *const dev_bt = DEVICE_DT_GET(DT_NODELABEL(bm83));

static const struct gpio_dt_spec gpio_unmute =
	GPIO_DT_SPEC_GET(DT_NODELABEL(mcu_unmute), gpios);
static const struct gpio_dt_spec gpio_rem_en =
	GPIO_DT_SPEC_GET(DT_NODELABEL(rem_out_en), gpios);
static const struct gpio_dt_spec gpio_ant_en =
	GPIO_DT_SPEC_GET(DT_NODELABEL(ant_pwr_en), gpios);

const char *stereo_source_name(enum stereo_source src)
{
	switch (src) {
	case STEREO_SRC_FM:
		return "FM";
	case STEREO_SRC_BT:
		return "Bluetooth";
	case STEREO_SRC_AUX:
		return "Aux In";
	default:
		return "Unknown";
	}
}

static void load_defaults_locked(void)
{
	memset(&g_state, 0, sizeof(g_state));
	g_state.power_on = true;
	g_state.source = STEREO_SRC_FM;
	strncpy(g_state.zones[0].name, "Helm", sizeof(g_state.zones[0].name) - 1U);
	strncpy(g_state.zones[1].name, "Cabin", sizeof(g_state.zones[1].name) - 1U);
	g_state.zones[0].volume = 8U;
	g_state.zones[0].limit = TAS6584_VOLUME_MAX;
	g_state.zones[1].volume = 8U;
	g_state.zones[1].limit = TAS6584_VOLUME_MAX;
	g_state.global_mute = false;
	g_state.hw_mute_active = false;
	g_state.vbat_droop_mute = false;
	g_state.amp_fault_mask = 0U;
	g_state.rem_fault_active = false;
	g_state.fm.freq_khz = 98500U;
	g_state.aux_gain_db = 9;
	g_state.vbat_mv = 12800U;
	g_vbat_env_mv = 12800U;
	g_vbat_recover_cnt = 0U;
	g_state.ant_ma = 45U;
	g_state.amp_temp_dc = 320;
	g_state.bt.play_status = BM83_PLAY_STOPPED;
	strcpy(g_state.bt.title, "No Bluetooth Device");
	strcpy(g_state.bt.artist, "-");
	strcpy(g_state.bt.album, "-");
}

static void apply_hardware_locked(void)
{
	bool eff_mute = !g_state.power_on || g_state.global_mute ||
			g_state.hw_mute_active || g_state.vbat_droop_mute ||
			(g_state.amp_fault_mask != 0U);

	if (device_is_ready(dev_amp)) {
		(void)tas6584_set_power(dev_amp, g_state.power_on &&
					!g_state.hw_mute_active && !g_state.vbat_droop_mute);
		for (uint8_t z = 0; z < STEREO_NUM_ZONES; z++) {
			uint8_t capped = MIN(g_state.zones[z].volume, g_state.zones[z].limit);

			(void)tas6584_set_zone_volume(dev_amp, z, capped);
		}
		(void)tas6584_set_mute(dev_amp, eff_mute);
	}

	if (device_is_ready(dev_dac)) {
		(void)pcm5102a_set_mute(dev_dac, eff_mute);
	}

	if (device_is_ready(dev_adc)) {
		(void)pcm1862_set_gain_db(dev_adc, g_state.aux_gain_db);
		(void)pcm1862_set_mute(dev_adc, eff_mute || (g_state.source != STEREO_SRC_AUX));
	}

	if (gpio_is_ready_dt(&gpio_unmute)) {
		(void)gpio_pin_set_dt(&gpio_unmute, eff_mute ? 0 : 1);
	}
	if (gpio_is_ready_dt(&gpio_rem_en)) {
		(void)gpio_pin_set_dt(&gpio_rem_en,
				      (g_state.power_on && !g_state.hw_mute_active &&
				       !g_state.vbat_droop_mute) ? 1 : 0);
	}
	if (gpio_is_ready_dt(&gpio_ant_en)) {
		(void)gpio_pin_set_dt(&gpio_ant_en,
				      (g_state.power_on && g_state.source == STEREO_SRC_FM) ? 1 : 0);
	}
}

static void on_bm83_state(const struct device *dev, const struct bm83_state *bt, void *user_data)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(user_data);

	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.bt = *bt;
	k_mutex_unlock(&g_lock);
	(void)stereo_core_broadcast_status();
}

int stereo_core_load_settings(void)
{
	struct fram_record rec;
	uint32_t calc_crc;
	int ret;

	if (!device_is_ready(dev_fram)) {
		LOG_WRN("FRAM not ready; using defaults");
		return -ENODEV;
	}

	ret = eeprom_read(dev_fram, STEREO_FRAM_OFFSET, &rec, sizeof(rec));
	if (ret < 0) {
		LOG_WRN("FRAM read failed (%d); using defaults", ret);
		return ret;
	}

	if (rec.magic != STEREO_FRAM_MAGIC || rec.version != STEREO_FRAM_VERSION) {
		LOG_INF("FRAM uninitialized (magic=0x%08x); using defaults", rec.magic);
		return -ENOENT;
	}

	calc_crc = crc32_ieee((const uint8_t *)&rec, offsetof(struct fram_record, crc32));
	if (calc_crc != rec.crc32) {
		LOG_WRN("FRAM CRC mismatch (got 0x%08x expected 0x%08x); falling back to defaults",
			rec.crc32, calc_crc);
		return -EILSEQ;
	}

	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.power_on = (rec.power_on != 0U);
	g_state.source = (rec.source < STEREO_NUM_SOURCES) ? (enum stereo_source)rec.source : STEREO_SRC_FM;
	for (uint8_t z = 0; z < STEREO_NUM_ZONES; z++) {
		uint8_t lim = MIN(rec.zone_limit[z], TAS6584_VOLUME_MAX);

		g_state.zones[z].limit = lim;
		g_state.zones[z].volume = MIN(rec.zone_vol[z], lim);
	}
	g_state.global_mute = (rec.global_mute != 0U);
	if (rec.aux_gain_db >= PCM1862_GAIN_MIN_DB && rec.aux_gain_db <= PCM1862_GAIN_MAX_DB) {
		g_state.aux_gain_db = rec.aux_gain_db;
	}
	if (rec.fm_freq_khz >= TEF6686_FM_MIN_KHZ && rec.fm_freq_khz <= TEF6686_FM_MAX_KHZ) {
		g_state.fm.freq_khz = rec.fm_freq_khz;
	}
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);

	LOG_INF("Loaded settings from FRAM (src=%s vol=%u/%u FM=%u kHz)",
		stereo_source_name(g_state.source),
		g_state.zones[0].volume, g_state.zones[1].volume,
		g_state.fm.freq_khz);
	return 0;
}

int stereo_core_save_settings(void)
{
	struct fram_record rec = {0};

	if (!device_is_ready(dev_fram)) {
		return -ENODEV;
	}

	k_mutex_lock(&g_lock, K_FOREVER);
	rec.magic = STEREO_FRAM_MAGIC;
	rec.version = STEREO_FRAM_VERSION;
	rec.power_on = g_state.power_on ? 1U : 0U;
	rec.source = (uint8_t)g_state.source;
	for (uint8_t z = 0; z < STEREO_NUM_ZONES; z++) {
		rec.zone_vol[z] = g_state.zones[z].volume;
		rec.zone_limit[z] = g_state.zones[z].limit;
	}
	rec.global_mute = g_state.global_mute ? 1U : 0U;
	rec.aux_gain_db = g_state.aux_gain_db;
	rec.fm_freq_khz = g_state.fm.freq_khz;
	k_mutex_unlock(&g_lock);

	rec.crc32 = crc32_ieee((const uint8_t *)&rec, offsetof(struct fram_record, crc32));
	return eeprom_write(dev_fram, STEREO_FRAM_OFFSET, &rec, sizeof(rec));
}

int stereo_core_init(void)
{
	k_mutex_init(&g_lock);
	load_defaults_locked();

	if (gpio_is_ready_dt(&gpio_unmute)) {
		(void)gpio_pin_configure_dt(&gpio_unmute, GPIO_OUTPUT_INACTIVE);
	}
	if (gpio_is_ready_dt(&gpio_rem_en)) {
		(void)gpio_pin_configure_dt(&gpio_rem_en, GPIO_OUTPUT_INACTIVE);
	}
	if (gpio_is_ready_dt(&gpio_ant_en)) {
		(void)gpio_pin_configure_dt(&gpio_ant_en, GPIO_OUTPUT_INACTIVE);
	}

	(void)stereo_core_load_settings();

	if (device_is_ready(dev_fm)) {
		(void)tef6686_tune_fm_khz(dev_fm, g_state.fm.freq_khz);
		(void)tef6686_get_status(dev_fm, &g_state.fm);
	}

	if (device_is_ready(dev_bt)) {
		(void)bm83_register_cb(dev_bt, on_bm83_state, NULL);
		(void)bm83_get_state(dev_bt, &g_state.bt);
	}

	k_mutex_lock(&g_lock, K_FOREVER);
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);

	LOG_INF("stereo_core initialized (power=%s src=%s FM=%u kHz)",
		g_state.power_on ? "ON" : "OFF",
		stereo_source_name(g_state.source),
		g_state.fm.freq_khz);
	return 0;
}

void stereo_core_register_n2k(struct n2k_ctx *ctx)
{
	k_mutex_lock(&g_lock, K_FOREVER);
	g_n2k = ctx;
	k_mutex_unlock(&g_lock);
}

void stereo_core_get_state(struct stereo_state *out)
{
	if (out == NULL) {
		return;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	*out = g_state;
	k_mutex_unlock(&g_lock);
}

void stereo_core_build_fusion_snapshot(const struct stereo_state *st,
				       struct fusion_status_snapshot *snap)
{
	memset(snap, 0, sizeof(*snap));
	snap->power_on = st->power_on;
	snap->muted = st->global_mute || st->hw_mute_active || st->vbat_droop_mute ||
		      (st->amp_fault_mask != 0U);
	snap->active_source_id = (uint8_t)st->source;
	snap->zone_vol[0] = st->zones[0].volume;
	snap->zone_vol[1] = st->zones[1].volume;
	snap->zone_limit[0] = st->zones[0].limit;
	snap->zone_limit[1] = st->zones[1].limit;
	snap->device_name = "Open Marine Stereo";
	snap->zone_name[0] = st->zones[0].name;
	snap->zone_name[1] = st->zones[1].name;
	snap->play_status = (uint8_t)st->bt.play_status;
	snap->track_len_s = st->bt.duration_s;
	snap->track_pos_s = st->bt.position_s;
	snap->track_title = st->bt.title;
	snap->artist = st->bt.artist;
	snap->album = st->bt.album;
	snap->fm_freq_khz = st->fm.freq_khz;
	snap->fm_rssi = st->fm.rssi;
	snap->rds_ps = st->fm.rds_ps;
	snap->rds_rt = st->fm.rds_rt;
}

int stereo_core_broadcast_status(void)
{
	struct stereo_state st;
	struct fusion_status_snapshot snap;
	struct n2k_ctx *ctx;

	k_mutex_lock(&g_lock, K_FOREVER);
	st = g_state;
	ctx = g_n2k;
	k_mutex_unlock(&g_lock);

	if (ctx == NULL) {
		return 0;
	}

	stereo_core_build_fusion_snapshot(&st, &snap);
	return fusion_link_broadcast_status(ctx, &snap);
}

int stereo_core_set_power(bool on)
{
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.power_on = on;
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_source(enum stereo_source src)
{
	if (src >= STEREO_NUM_SOURCES) {
		return -EINVAL;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.source = src;
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_zone_volume(uint8_t zone, uint8_t vol)
{
	if (zone >= STEREO_NUM_ZONES) {
		return -EINVAL;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.zones[zone].volume = MIN(vol, g_state.zones[zone].limit);
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_zone_limit(uint8_t zone, uint8_t limit)
{
	if (zone >= STEREO_NUM_ZONES) {
		return -EINVAL;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.zones[zone].limit = MIN(limit, TAS6584_VOLUME_MAX);
	g_state.zones[zone].volume = MIN(g_state.zones[zone].volume, g_state.zones[zone].limit);
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_mute(bool muted)
{
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.global_mute = muted;
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_hw_mute(bool active)
{
	bool changed;

	k_mutex_lock(&g_lock, K_FOREVER);
	changed = (g_state.hw_mute_active != active);
	g_state.hw_mute_active = active;
	if (changed) {
		apply_hardware_locked();
	}
	k_mutex_unlock(&g_lock);
	if (changed && active) {
		LOG_WRN("/HW_MUTE ASSERTED - outputs hard-muted!");
	} else if (changed && !active) {
		LOG_INF("/HW_MUTE released");
	}
	return 0;
}

int stereo_core_set_amp_fault(uint8_t fault_mask)
{
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.amp_fault_mask = fault_mask;
	apply_hardware_locked();
	k_mutex_unlock(&g_lock);
	if (fault_mask != 0U) {
		LOG_ERR("TAS6584 fault mask 0x%02x - outputs muted", fault_mask);
	}
	return 0;
}

void stereo_core_set_rem_fault(bool active)
{
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.rem_fault_active = active;
	k_mutex_unlock(&g_lock);
}

void stereo_core_set_telemetry(uint32_t vbat_mv, uint32_t ant_ma, int16_t amp_temp_dc)
{
	bool changed = false;
	bool droop_mute;

	k_mutex_lock(&g_lock, K_FOREVER);
	droop_mute = g_state.vbat_droop_mute;
	if (vbat_mv > 0U) {
		if (g_vbat_env_mv == 0U) {
			g_vbat_env_mv = vbat_mv;
		}
		if (vbat_mv < VBAT_FLOOR_FALL_MV ||
		    (g_vbat_env_mv >= VBAT_FLOOR_RISE_MV &&
		     (vbat_mv * 100U) < (g_vbat_env_mv * VBAT_DROOP_TRIP_PCT))) {
			droop_mute = true;
			g_vbat_recover_cnt = 0U;
			/* Decay envelope slowly while tripped so a step drop stays muted */
			g_vbat_env_mv = ((g_vbat_env_mv * 15U) + vbat_mv) / 16U;
		} else {
			if (vbat_mv > g_vbat_env_mv) {
				g_vbat_env_mv = ((g_vbat_env_mv * 3U) + vbat_mv) / 4U;
			} else {
				g_vbat_env_mv = ((g_vbat_env_mv * 7U) + vbat_mv) / 8U;
			}
			if (droop_mute) {
				if (vbat_mv >= VBAT_FLOOR_RISE_MV &&
				    (vbat_mv * 100U) >= (g_vbat_env_mv * VBAT_DROOP_RECOV_PCT)) {
					g_vbat_recover_cnt++;
					if (g_vbat_recover_cnt >= VBAT_RECOV_STABLE_SAMPLES) {
						droop_mute = false;
						g_vbat_recover_cnt = 0U;
					}
				} else {
					g_vbat_recover_cnt = 0U;
				}
			}
		}
	}

	g_state.vbat_mv = vbat_mv;
	g_state.ant_ma = ant_ma;
	g_state.amp_temp_dc = amp_temp_dc;
	if (g_state.vbat_droop_mute != droop_mute) {
		g_state.vbat_droop_mute = droop_mute;
		changed = true;
		apply_hardware_locked();
	}
	k_mutex_unlock(&g_lock);

	if (changed && droop_mute) {
		LOG_WRN("VBAT fast droop/brownout (%u mV) - outputs muted", vbat_mv);
	} else if (changed && !droop_mute) {
		LOG_INF("VBAT recovered (%u mV) - droop mute released", vbat_mv);
	}
}

int stereo_core_tune_fm(uint32_t freq_khz)
{
	struct tef6686_status fm_st;
	int ret;

	if (!device_is_ready(dev_fm)) {
		return -ENODEV;
	}
	ret = tef6686_tune_fm_khz(dev_fm, freq_khz);
	if (ret < 0) {
		return ret;
	}
	ret = tef6686_get_status(dev_fm, &fm_st);
	if (ret < 0) {
		return ret;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.fm = fm_st;
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_seek_fm(bool up, uint32_t *found_khz)
{
	struct tef6686_status fm_st;
	int ret;

	if (!device_is_ready(dev_fm)) {
		return -ENODEV;
	}
	ret = tef6686_seek(dev_fm, up, found_khz);
	if (ret < 0) {
		return ret;
	}
	ret = tef6686_get_status(dev_fm, &fm_st);
	if (ret < 0) {
		return ret;
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.fm = fm_st;
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_set_aux_gain(int8_t gain_db)
{
	int ret = 0;

	if (gain_db < PCM1862_GAIN_MIN_DB || gain_db > PCM1862_GAIN_MAX_DB) {
		return -EINVAL;
	}
	if (device_is_ready(dev_adc)) {
		ret = pcm1862_set_gain_db(dev_adc, gain_db);
		if (ret < 0) {
			return ret;
		}
	}
	k_mutex_lock(&g_lock, K_FOREVER);
	g_state.aux_gain_db = gain_db;
	k_mutex_unlock(&g_lock);
	return 0;
}

int stereo_core_bt_cmd(enum bm83_media_cmd cmd)
{
	if (!device_is_ready(dev_bt)) {
		return -ENODEV;
	}
	return bm83_send_media_cmd(dev_bt, cmd);
}

int stereo_core_bt_inject_state(const struct bm83_state *bt)
{
	if (!device_is_ready(dev_bt)) {
		return -ENODEV;
	}
	return bm83_sim_inject_state(dev_bt, bt);
}

int stereo_core_handle_fusion_cmd(const struct fusion_cmd *cmd, bool *broadcast_needed)
{
	int ret = 0;

	if (cmd == NULL) {
		return -EINVAL;
	}
	if (broadcast_needed != NULL) {
		*broadcast_needed = true;
	}

	switch (cmd->prop_id) {
	case FUSION_CMD_REQUEST_STATUS:
		return 0;
	case FUSION_CMD_SET_POWER:
		return stereo_core_set_power(cmd->power_state == FUSION_POWER_ON);
	case FUSION_CMD_SET_MUTE:
		return stereo_core_set_mute(cmd->mute_cmd == FUSION_MUTE_ON);
	case FUSION_CMD_SET_SOURCE:
		return stereo_core_set_source((enum stereo_source)cmd->source_id);
	case FUSION_CMD_SET_ZONE_VOLUME:
		return stereo_core_set_zone_volume(cmd->zone_val.zone, cmd->zone_val.value);
	case FUSION_CMD_SET_VOLUME_LIMIT:
		return stereo_core_set_zone_limit(cmd->zone_val.zone, cmd->zone_val.value);
	case FUSION_CMD_SET_ALL_VOLUMES:
		ret |= stereo_core_set_zone_volume(0U, cmd->all_vols[0]);
		ret |= stereo_core_set_zone_volume(1U, cmd->all_vols[1]);
		return ret;
	case FUSION_CMD_MEDIA_CONTROL:
		switch (cmd->media.command) {
		case FUSION_MEDIA_PLAY:
			return stereo_core_bt_cmd(BM83_CMD_PLAY);
		case FUSION_MEDIA_PAUSE:
			return stereo_core_bt_cmd(BM83_CMD_PAUSE);
		case FUSION_MEDIA_NEXT:
			return stereo_core_bt_cmd(BM83_CMD_NEXT);
		case FUSION_MEDIA_PREV:
			return stereo_core_bt_cmd(BM83_CMD_PREV);
		default:
			return -ENOTSUP;
		}
	case FUSION_CMD_TUNER_COMMAND:
		switch (cmd->tuner.command) {
		case FUSION_TUNER_SEEK_UP:
			return stereo_core_seek_fm(true, NULL);
		case FUSION_TUNER_SEEK_DOWN:
			return stereo_core_seek_fm(false, NULL);
		case FUSION_TUNER_TUNE_UP: {
			struct stereo_state st;

			stereo_core_get_state(&st);
			return stereo_core_tune_fm(MIN(st.fm.freq_khz + TEF6686_FM_STEP_KHZ,
						       TEF6686_FM_MAX_KHZ));
		}
		case FUSION_TUNER_TUNE_DOWN: {
			struct stereo_state st;

			stereo_core_get_state(&st);
			return stereo_core_tune_fm(MAX(st.fm.freq_khz - TEF6686_FM_STEP_KHZ,
						       TEF6686_FM_MIN_KHZ));
		}
		case FUSION_TUNER_TUNE_DIRECT:
			return stereo_core_tune_fm(cmd->tuner.freq_khz);
		default:
			return -ENOTSUP;
		}
	default:
		if (broadcast_needed != NULL) {
			*broadcast_needed = false;
		}
		return -ENOTSUP;
	}
}
