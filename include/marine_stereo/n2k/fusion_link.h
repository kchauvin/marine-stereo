/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_N2K_FUSION_LINK_H_
#define MARINE_STEREO_N2K_FUSION_LINK_H_

#include <stdbool.h>
#include <stdint.h>
#include <marine_stereo/n2k/n2k_can.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Wire-exact 2-byte Fusion proprietary header:
 * mfg=419 (11 bits) | rsv=3 (2 bits) | ind=4 (3 bits) => 0x99A3 LE => {0xA3, 0x99}
 */
#define FUSION_HDR_B0                  0xA3U
#define FUSION_HDR_B1                  0x99U

/* PGN 126720 Command Proprietary IDs (canboat.json verified) */
#define FUSION_CMD_REQUEST_STATUS      1U
#define FUSION_CMD_SET_SOURCE          2U
#define FUSION_CMD_MEDIA_CONTROL       3U
#define FUSION_CMD_TUNER_COMMAND       5U
#define FUSION_CMD_SET_MUTE            17U
#define FUSION_CMD_SET_VOLUME_LIMIT    23U
#define FUSION_CMD_SET_ZONE_VOLUME     24U
#define FUSION_CMD_SET_ALL_VOLUMES     25U
#define FUSION_CMD_SET_POWER           28U

/* PGN 130820 Status Message IDs (canboat.json verified) */
#define FUSION_MSG_SOURCE              32770U
#define FUSION_MSG_SOURCE_COUNT        32771U
#define FUSION_MSG_MEDIA               32772U
#define FUSION_MSG_TRACK_NAME          32773U
#define FUSION_MSG_ARTIST_NAME         32774U
#define FUSION_MSG_ALBUM_NAME          32775U
#define FUSION_MSG_TUNER               32779U
#define FUSION_MSG_MUTE                32791U
#define FUSION_MSG_VOLUME_LIMITS       32796U
#define FUSION_MSG_VOLUMES             32797U
#define FUSION_MSG_POWER_STATE         32800U
#define FUSION_MSG_DEVICE_NAME         32801U
#define FUSION_MSG_ZONE_NAME           32813U
#define FUSION_MSG_RDS_DATA            32850U

/* Lookup values (canboat.json verified) */
#define FUSION_MEDIA_PLAY              1U
#define FUSION_MEDIA_PAUSE             2U
#define FUSION_MEDIA_NEXT              4U
#define FUSION_MEDIA_PREV              6U

#define FUSION_TUNER_SEEK_UP           1U
#define FUSION_TUNER_TUNE_UP           2U
#define FUSION_TUNER_SEEK_DOWN         3U
#define FUSION_TUNER_TUNE_DOWN         4U
#define FUSION_TUNER_TUNE_DIRECT       5U

#define FUSION_MUTE_ON                 1U
#define FUSION_MUTE_OFF                2U

#define FUSION_POWER_ON                1U
#define FUSION_POWER_OFF               2U

#define FUSION_SRC_TYPE_FM             1U
#define FUSION_SRC_TYPE_AUX            2U
#define FUSION_SRC_TYPE_BT             10U

struct fusion_cmd {
	uint16_t prop_id;
	union {
		uint8_t source_id;
		struct {
			uint8_t source_id;
			uint8_t command;
		} media;
		struct {
			uint8_t source_id;
			uint8_t command;
			uint32_t freq_khz;
		} tuner;
		uint8_t mute_cmd;
		struct {
			uint8_t zone;
			uint8_t value;
		} zone_val;
		uint8_t all_vols[4];
		uint8_t power_state;
	};
};

struct fusion_status_snapshot {
	bool power_on;
	bool muted;
	uint8_t active_source_id;
	uint8_t zone_vol[2];
	uint8_t zone_limit[2];
	const char *device_name;
	const char *zone_name[2];
	uint8_t play_status;
	uint32_t track_len_s;
	uint32_t track_pos_s;
	const char *track_title;
	const char *artist;
	const char *album;
	uint32_t fm_freq_khz;
	uint8_t fm_rssi;
	const char *rds_ps;
	const char *rds_rt;
};

int fusion_link_encode_string_lz(uint8_t *dst, size_t max_len, const char *str);
int fusion_link_handle_pgn126720(const uint8_t *data, uint8_t len, struct fusion_cmd *out);

int fusion_link_encode_power(uint8_t *buf, size_t max_len, bool on);
int fusion_link_encode_mute(uint8_t *buf, size_t max_len, bool muted);
int fusion_link_encode_volumes(uint8_t *buf, size_t max_len, uint8_t z1, uint8_t z2);
int fusion_link_encode_volume_limits(uint8_t *buf, size_t max_len, uint8_t l1, uint8_t l2);
int fusion_link_encode_source_count(uint8_t *buf, size_t max_len, uint8_t count);
int fusion_link_encode_source(uint8_t *buf, size_t max_len, uint8_t src_id,
			      uint8_t cur_src_id, uint8_t src_type, const char *name);
int fusion_link_encode_device_name(uint8_t *buf, size_t max_len, const char *name);
int fusion_link_encode_zone_name(uint8_t *buf, size_t max_len, uint8_t zone, const char *name);
int fusion_link_encode_media(uint8_t *buf, size_t max_len, uint8_t src_id,
			     uint16_t play_status, uint32_t len_s, uint32_t pos_s);
int fusion_link_encode_text(uint8_t *buf, size_t max_len, uint16_t msg_id,
			    uint8_t src_id, uint32_t index, const char *text);
int fusion_link_encode_tuner(uint8_t *buf, size_t max_len, uint8_t src_id,
			     uint32_t freq_khz, uint8_t rssi, const char *label);
int fusion_link_encode_rds(uint8_t *buf, size_t max_len, uint8_t src_id,
			   uint8_t rds_type, uint8_t pty, const char *rds_text);

int fusion_link_encode_cmd_set_power(uint8_t *buf, size_t max_len, bool on);
int fusion_link_encode_cmd_set_mute(uint8_t *buf, size_t max_len, bool muted);
int fusion_link_encode_cmd_set_source(uint8_t *buf, size_t max_len, uint8_t src_id);
int fusion_link_encode_cmd_set_zone_vol(uint8_t *buf, size_t max_len, uint8_t zone, uint8_t vol);
int fusion_link_encode_cmd_tuner(uint8_t *buf, size_t max_len, uint8_t src_id,
				 uint8_t command, uint32_t freq_khz);
int fusion_link_encode_cmd_media(uint8_t *buf, size_t max_len, uint8_t src_id, uint8_t command);
int fusion_link_encode_cmd_request_status(uint8_t *buf, size_t max_len);

int fusion_link_broadcast_status(struct n2k_ctx *ctx, const struct fusion_status_snapshot *st);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_N2K_FUSION_LINK_H_ */
