/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_DRIVERS_PCM5102A_H_
#define MARINE_STEREO_DRIVERS_PCM5102A_H_

#include <stdbool.h>
#include <zephyr/device.h>

#ifdef __cplusplus
extern "C" {
#endif

int pcm5102a_set_mute(const struct device *dev, bool muted);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_DRIVERS_PCM5102A_H_ */
