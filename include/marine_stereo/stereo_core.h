/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_CORE_H_
#define MARINE_STEREO_CORE_H_

#include <stdbool.h>
#include <stdint.h>
#include <marine_stereo/drivers/bm83.h>
#include <marine_stereo/drivers/tef6686.h>
#include <marine_stereo/n2k/fusion_link.h>

#ifdef __cplusplus
extern "C" {
#endif

#define STEREO_NUM_ZONES      2U
#define STEREO_NUM_SOURCES    3U
#define STEREO_FRAM_MAGIC     0x4D535456U /* "MSTV" */
#define STEREO_FRAM_VERSION   1U
#define STEREO_FRAM_OFFSET    0U

enum stereo_source {
	STEREO_SRC_FM  = 0,
	STEREO_SRC_BT  = 1,
	STEREO_SRC_AUX = 2,
};

struct stereo_zone {
	char name[16];
	uint8_t volume;
	uint8_t limit;
};

struct stereo_state {
	bool power_on;
	enum stereo_source source;
	struct stereo_zone zones[STEREO_NUM_ZONES];
	bool global_mute;
	bool hw_mute_active;
	bool vbat_droop_mute;
	uint8_t amp_fault_mask;
	bool rem_fault_active;
	struct tef6686_status fm;
	struct bm83_state bt;
	int8_t aux_gain_db;
	uint32_t vbat_mv;
	uint32_t ant_ma;
	int16_t amp_temp_dc; /* tenths of deg C */
};

int stereo_core_init(void);
void stereo_core_register_n2k(struct n2k_ctx *ctx);
void stereo_core_get_state(struct stereo_state *out);
void stereo_core_build_fusion_snapshot(const struct stereo_state *st,
				       struct fusion_status_snapshot *snap);

int stereo_core_set_power(bool on);
int stereo_core_set_source(enum stereo_source src);
int stereo_core_set_zone_volume(uint8_t zone, uint8_t vol);
int stereo_core_set_zone_limit(uint8_t zone, uint8_t limit);
int stereo_core_set_mute(bool muted);
int stereo_core_set_hw_mute(bool active);
int stereo_core_set_amp_fault(uint8_t fault_mask);
void stereo_core_set_rem_fault(bool active);
void stereo_core_set_telemetry(uint32_t vbat_mv, uint32_t ant_ma, int16_t amp_temp_dc);

int stereo_core_tune_fm(uint32_t freq_khz);
int stereo_core_seek_fm(bool up, uint32_t *found_khz);
int stereo_core_set_aux_gain(int8_t gain_db);
int stereo_core_bt_cmd(enum bm83_media_cmd cmd);
int stereo_core_bt_inject_state(const struct bm83_state *bt);

int stereo_core_save_settings(void);
int stereo_core_load_settings(void);

int stereo_core_handle_fusion_cmd(const struct fusion_cmd *cmd, bool *broadcast_needed);
int stereo_core_broadcast_status(void);

const char *stereo_source_name(enum stereo_source src);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_CORE_H_ */
