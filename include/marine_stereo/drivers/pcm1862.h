/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_DRIVERS_PCM1862_H_
#define MARINE_STEREO_DRIVERS_PCM1862_H_

#include <stdbool.h>
#include <stdint.h>
#include <zephyr/device.h>

#ifdef CONFIG_EMUL
#include <zephyr/drivers/emul.h>
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define PCM1862_GAIN_MIN_DB  (-12)
#define PCM1862_GAIN_MAX_DB  (32)

int pcm1862_set_gain_db(const struct device *dev, int8_t gain_db);
int pcm1862_get_gain_db(const struct device *dev, int8_t *gain_db);
int pcm1862_set_mute(const struct device *dev, bool muted);

#ifdef CONFIG_EMUL
int emul_pcm1862_get_reg(const struct emul *target, uint8_t reg, uint8_t *val);
#endif

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_DRIVERS_PCM1862_H_ */
