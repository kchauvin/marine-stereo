/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_DRIVERS_TAS6584_H_
#define MARINE_STEREO_DRIVERS_TAS6584_H_

#include <stdbool.h>
#include <stdint.h>
#include <zephyr/device.h>

#ifdef CONFIG_EMUL
#include <zephyr/drivers/emul.h>
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define TAS6584_NUM_ZONES      2
#define TAS6584_VOLUME_MIN     0
#define TAS6584_VOLUME_MAX     24

/* Bitmasks returned by tas6584_get_fault_status() */
#define TAS6584_FAULT_OVERCURRENT  BIT(0)
#define TAS6584_FAULT_OVERTEMP     BIT(1)
#define TAS6584_FAULT_DC_DETECT    BIT(2)
#define TAS6584_FAULT_PVDD_UV      BIT(3)
#define TAS6584_FAULT_PVDD_OV      BIT(4)
#define TAS6584_FAULT_CLOCK        BIT(5)
#define TAS6584_WARN_CLIP_OTW      BIT(7)

int tas6584_set_power(const struct device *dev, bool on);
int tas6584_set_zone_volume(const struct device *dev, uint8_t zone, uint8_t vol_0_24);
int tas6584_set_mute(const struct device *dev, bool muted);
int tas6584_get_fault_status(const struct device *dev, uint8_t *fault_mask);

#ifdef CONFIG_EMUL
int emul_tas6584_get_reg(const struct emul *target, uint8_t reg, uint8_t *val);
int emul_tas6584_inject_fault(const struct emul *target, uint8_t fault_mask);
#endif

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_DRIVERS_TAS6584_H_ */
