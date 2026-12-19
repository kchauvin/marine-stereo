/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * TI TAS6584-Q1 4-channel Class-D TDM amplifier driver.
 * Base page registers follow the verified TI TAS6424/TAS6584-family control map
 * (Linux sound/soc/codecs/tas6424.h & TI SLOA323/SLOA325).
 * NDA-gated PPC3 DSP/Class-H book writes can be added via a separate config blob.
 */

#define DT_DRV_COMPAT ti_tas6584

#include <errno.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/tas6584.h>
#include "tas6584_regs.h"

LOG_MODULE_REGISTER(tas6584, CONFIG_LOG_DEFAULT_LEVEL);

struct tas6584_config {
	struct i2c_dt_spec i2c;
	struct gpio_dt_spec pd_gpio;
	struct gpio_dt_spec fault_gpio;
	struct gpio_dt_spec warn_gpio;
};

static uint8_t tas6584_scale_volume(uint8_t vol_0_24)
{
	if (vol_0_24 == 0U) {
		return 0x00U;
	}
	if (vol_0_24 >= TAS6584_VOLUME_MAX) {
		return TAS6584_VOL_0DB_REG;
	}
	/* Map 1..24 Fusion-Link steps smoothly up to 0 dB (0xCF) */
	return (uint8_t)(((uint32_t)vol_0_24 * TAS6584_VOL_0DB_REG) / TAS6584_VOLUME_MAX);
}

int tas6584_set_power(const struct device *dev, bool on)
{
	const struct tas6584_config *cfg = dev->config;
	int ret;

	/* pd-gpios is GPIO_ACTIVE_LOW: logical 1 = asserted power-down */
	if (cfg->pd_gpio.port != NULL) {
		ret = gpio_pin_set_dt(&cfg->pd_gpio, on ? 0 : 1);
		if (ret < 0) {
			return ret;
		}
	}

	return i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_CH_STATE_CTRL,
				     on ? TAS6584_ALL_STATE_PLAY : TAS6584_ALL_STATE_HIZ);
}

int tas6584_set_zone_volume(const struct device *dev, uint8_t zone, uint8_t vol_0_24)
{
	const struct tas6584_config *cfg = dev->config;
	uint8_t reg_l;
	uint8_t reg_r;
	uint8_t hw_vol;
	int ret;

	if (zone >= TAS6584_NUM_ZONES) {
		return -EINVAL;
	}
	if (vol_0_24 > TAS6584_VOLUME_MAX) {
		vol_0_24 = TAS6584_VOLUME_MAX;
	}

	hw_vol = tas6584_scale_volume(vol_0_24);
	if (zone == 0U) {
		/* Zone 0 (Helm): CH1 + CH2 */
		reg_l = TAS6584_REG_CH1_VOL_CTRL;
		reg_r = TAS6584_REG_CH2_VOL_CTRL;
	} else {
		/* Zone 1 (Cabin): CH3 + CH4 */
		reg_l = TAS6584_REG_CH3_VOL_CTRL;
		reg_r = TAS6584_REG_CH4_VOL_CTRL;
	}

	ret = i2c_reg_write_byte_dt(&cfg->i2c, reg_l, hw_vol);
	if (ret < 0) {
		return ret;
	}
	return i2c_reg_write_byte_dt(&cfg->i2c, reg_r, hw_vol);
}

int tas6584_set_mute(const struct device *dev, bool muted)
{
	const struct tas6584_config *cfg = dev->config;

	return i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_CH_STATE_CTRL,
				     muted ? TAS6584_ALL_STATE_MUTE : TAS6584_ALL_STATE_PLAY);
}

int tas6584_get_fault_status(const struct device *dev, uint8_t *fault_mask)
{
	const struct tas6584_config *cfg = dev->config;
	uint8_t ch_fault = 0U;
	uint8_t gf1 = 0U;
	uint8_t gf2 = 0U;
	uint8_t warn = 0U;
	uint8_t mask = 0U;
	int ret;

	if (fault_mask == NULL) {
		return -EINVAL;
	}

	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_CHANNEL_FAULT, &ch_fault);
	if (ret < 0) {
		return ret;
	}
	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_GLOB_FAULT1, &gf1);
	if (ret < 0) {
		return ret;
	}
	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_GLOB_FAULT2, &gf2);
	if (ret < 0) {
		return ret;
	}
	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_WARN, &warn);
	if (ret < 0) {
		return ret;
	}

	if ((ch_fault & TAS6584_CHFAULT_OC_MASK) != 0U) {
		mask |= TAS6584_FAULT_OVERCURRENT;
	}
	if ((ch_fault & TAS6584_CHFAULT_DC_MASK) != 0U) {
		mask |= TAS6584_FAULT_DC_DETECT;
	}
	if ((gf1 & TAS6584_GFAULT1_CLOCK) != 0U) {
		mask |= TAS6584_FAULT_CLOCK;
	}
	if ((gf1 & (TAS6584_GFAULT1_PVDD_UV | TAS6584_GFAULT1_VBAT_UV)) != 0U) {
		mask |= TAS6584_FAULT_PVDD_UV;
	}
	if ((gf1 & (TAS6584_GFAULT1_PVDD_OV | TAS6584_GFAULT1_VBAT_OV)) != 0U) {
		mask |= TAS6584_FAULT_PVDD_OV;
	}
	if ((gf2 & (TAS6584_GFAULT2_OTSD | TAS6584_GFAULT2_OTSD_CH_MASK)) != 0U) {
		mask |= TAS6584_FAULT_OVERTEMP;
	}
	if ((warn & TAS6584_WARN_OTW_MASK) != 0U) {
		mask |= TAS6584_WARN_CLIP_OTW;
	}

	*fault_mask = mask;
	return 0;
}

static int tas6584_init(const struct device *dev)
{
	const struct tas6584_config *cfg = dev->config;
	int ret;

	if (!i2c_is_ready_dt(&cfg->i2c)) {
		LOG_ERR("I2C bus %s not ready", cfg->i2c.bus->name);
		return -ENODEV;
	}

	if (cfg->pd_gpio.port != NULL && gpio_is_ready_dt(&cfg->pd_gpio)) {
		ret = gpio_pin_configure_dt(&cfg->pd_gpio, GPIO_OUTPUT_ACTIVE);
		if (ret < 0) {
			LOG_WRN("Failed to configure TAS6584 PD_N gpio: %d", ret);
		}
	}
	if (cfg->fault_gpio.port != NULL && gpio_is_ready_dt(&cfg->fault_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->fault_gpio, GPIO_INPUT);
	}
	if (cfg->warn_gpio.port != NULL && gpio_is_ready_dt(&cfg->warn_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->warn_gpio, GPIO_INPUT);
	}

	/* Soft reset amplifier control registers */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_MODE_CTRL, TAS6584_MODE_RESET);
	if (ret < 0) {
		LOG_ERR("TAS6584 reset failed at 0x%02x: %d", cfg->i2c.addr, ret);
		return ret;
	}

	/* Configure Serial Audio Port: 48 kHz DSP/TDM input */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_SAP_CTRL,
				    TAS6584_SAP_RATE_48000 | TAS6584_SAP_FMT_DSP_TDM);
	if (ret < 0) {
		return ret;
	}

	/* Clear any stale latched faults from power-up */
	(void)i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_MISC_CTRL3,
				    TAS6584_MISC3_CLEAR_FAULT);

	/* Safe boot state: all channels muted until stereo_core explicitly unmutes */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_CH_STATE_CTRL,
				    TAS6584_ALL_STATE_MUTE);
	if (ret < 0) {
		return ret;
	}

	LOG_INF("TAS6584-Q1 ready at I2C 0x%02x (48 kHz TDM, all channels muted)",
		cfg->i2c.addr);
	return 0;
}

#define TAS6584_INIT(inst)                                                      \
	static const struct tas6584_config tas6584_cfg_##inst = {               \
		.i2c = I2C_DT_SPEC_INST_GET(inst),                              \
		.pd_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, pd_gpios, {0}),       \
		.fault_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, fault_gpios, {0}), \
		.warn_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, warn_gpios, {0}),   \
	};                                                                      \
	DEVICE_DT_INST_DEFINE(inst, tas6584_init, NULL, NULL,                   \
			      &tas6584_cfg_##inst, POST_KERNEL,                 \
			      CONFIG_I2C_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(TAS6584_INIT)
