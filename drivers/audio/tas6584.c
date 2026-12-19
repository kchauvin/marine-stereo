/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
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

	return i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_POWER_CTRL,
				     on ? TAS6584_POWER_PLAY : 0x00U);
}

int tas6584_set_zone_volume(const struct device *dev, uint8_t zone, uint8_t vol_0_24)
{
	const struct tas6584_config *cfg = dev->config;
	uint8_t reg;

	if (zone >= TAS6584_NUM_ZONES) {
		return -EINVAL;
	}
	if (vol_0_24 > TAS6584_VOLUME_MAX) {
		vol_0_24 = TAS6584_VOLUME_MAX;
	}

	reg = (zone == 0U) ? TAS6584_REG_VOL_ZONE1 : TAS6584_REG_VOL_ZONE2;
	return i2c_reg_write_byte_dt(&cfg->i2c, reg, vol_0_24);
}

int tas6584_set_mute(const struct device *dev, bool muted)
{
	const struct tas6584_config *cfg = dev->config;

	return i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_MUTE,
				     muted ? TAS6584_MUTE_ALL_MASK : 0x00U);
}

int tas6584_get_fault_status(const struct device *dev, uint8_t *fault_mask)
{
	const struct tas6584_config *cfg = dev->config;
	uint8_t val = 0U;
	int ret;

	if (fault_mask == NULL) {
		return -EINVAL;
	}

	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_FAULT_STATUS, &val);
	if (ret < 0) {
		return ret;
	}

	*fault_mask = val;
	return 0;
}

static int tas6584_init(const struct device *dev)
{
	const struct tas6584_config *cfg = dev->config;
	uint8_t dev_id = 0U;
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

	ret = i2c_reg_read_byte_dt(&cfg->i2c, TAS6584_REG_DEVICE_ID, &dev_id);
	if (ret < 0) {
		LOG_ERR("TAS6584 ID read failed at 0x%02x: %d", cfg->i2c.addr, ret);
		return ret;
	}

	/* Safe boot state: muted until stereo_core explicitly unmutes */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, TAS6584_REG_MUTE, TAS6584_MUTE_ALL_MASK);
	if (ret < 0) {
		return ret;
	}

	LOG_INF("TAS6584-Q1 ready at I2C 0x%02x (ID=0x%02x)", cfg->i2c.addr, dev_id);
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
