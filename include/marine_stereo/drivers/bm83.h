/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_DRIVERS_BM83_H_
#define MARINE_STEREO_DRIVERS_BM83_H_

#include <stdbool.h>
#include <stdint.h>
#include <zephyr/device.h>

#ifdef __cplusplus
extern "C" {
#endif

enum bm83_play_status {
	BM83_PLAY_INVALID = 0,
	BM83_PLAY_PLAYING = 1,
	BM83_PLAY_PAUSED  = 2,
	BM83_PLAY_STOPPED = 3,
};

enum bm83_media_cmd {
	BM83_CMD_PLAY  = 0,
	BM83_CMD_PAUSE = 1,
	BM83_CMD_NEXT  = 2,
	BM83_CMD_PREV  = 3,
};

struct bm83_state {
	bool connected;
	enum bm83_play_status play_status;
	char title[64];
	char artist[64];
	char album[64];
	uint32_t duration_s;
	uint32_t position_s;
};

typedef void (*bm83_state_cb_t)(const struct device *dev,
				const struct bm83_state *state,
				void *user_data);

int bm83_send_media_cmd(const struct device *dev, enum bm83_media_cmd cmd);
int bm83_get_state(const struct device *dev, struct bm83_state *st);
int bm83_register_cb(const struct device *dev, bm83_state_cb_t cb, void *user_data);
int bm83_sim_inject_state(const struct device *dev, const struct bm83_state *st);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_DRIVERS_BM83_H_ */
