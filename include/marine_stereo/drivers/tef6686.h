/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_DRIVERS_TEF6686_H_
#define MARINE_STEREO_DRIVERS_TEF6686_H_

#include <stdbool.h>
#include <stdint.h>
#include <zephyr/device.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TEF6686_FM_MIN_KHZ   87500U
#define TEF6686_FM_MAX_KHZ   108000U
#define TEF6686_FM_STEP_KHZ  200U

struct tef6686_status {
	uint32_t freq_khz;
	uint8_t rssi;
	bool stereo;
	char rds_ps[9];
	char rds_rt[65];
};

int tef6686_tune_fm_khz(const struct device *dev, uint32_t freq_khz);
int tef6686_seek(const struct device *dev, bool up, uint32_t *found_khz);
int tef6686_get_status(const struct device *dev, struct tef6686_status *st);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_DRIVERS_TEF6686_H_ */
