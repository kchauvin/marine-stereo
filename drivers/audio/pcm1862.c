/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT ti_pcm1862

#include <errno.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/pcm1862.h>
#include "pcm1862_regs.h"

LOG_MODULE_REGISTER(pcm1862, CONFIG_LOG_DEFAULT_LEVEL);

struct pcm1862_config {
	struct i2c_dt_spec i2c;
	struct gpio_dt_spec int_gpio;
};

int pcm1862_set_gain_db(const struct device *dev, int8_t gain_db)
{
	const struct pcm1862_config *cfg = dev->config;
	uint8_t val;
	int ret;

	if (gain_db < PCM1862_GAIN_MIN_DB || gain_db > PCM1862_GAIN_MAX_DB) {
		return -EINVAL;
	}

	val = (uint8_t)(int8_t)(gain_db * 2);
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PGA_L, val);
	if (ret < 0) {
		return ret;
	}
	return i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PGA_R, val);
}

int pcm1862_get_gain_db(const struct device *dev, int8_t *gain_db)
{
	const struct pcm1862_config *cfg = dev->config;
	uint8_t val = 0U;
	int ret;

	if (gain_db == NULL) {
		return -EINVAL;
	}

	ret = i2c_reg_read_byte_dt(&cfg->i2c, PCM1862_REG_PGA_L, &val);
	if (ret < 0) {
		return ret;
	}

	*gain_db = (int8_t)((int8_t)val / 2);
	return 0;
}

int pcm1862_set_mute(const struct device *dev, bool muted)
{
	const struct pcm1862_config *cfg = dev->config;

	return i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_ADC_CTRL,
				     muted ? PCM1862_ADC_MUTE_MASK : 0x00U);
}

static int pcm1862_init(const struct device *dev)
{
	const struct pcm1862_config *cfg = dev->config;
	int ret;

	if (!i2c_is_ready_dt(&cfg->i2c)) {
		LOG_ERR("I2C bus %s not ready", cfg->i2c.bus->name);
		return -ENODEV;
	}

	if (cfg->int_gpio.port != NULL && gpio_is_ready_dt(&cfg->int_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->int_gpio, GPIO_INPUT);
	}

	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PAGE, 0x00U);
	if (ret < 0) {
		LOG_ERR("PCM1862 init failed at 0x%02x: %d", cfg->i2c.addr, ret);
		return ret;
	}

	LOG_INF("PCM1862 ADC ready at I2C 0x%02x", cfg->i2c.addr);
	return 0;
}

#define PCM1862_INIT(inst)                                                      \
	static const struct pcm1862_config pcm1862_cfg_##inst = {               \
		.i2c = I2C_DT_SPEC_INST_GET(inst),                              \
		.int_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, int_gpios, {0}),     \
	};                                                                      \
	DEVICE_DT_INST_DEFINE(inst, pcm1862_init, NULL, NULL,                   \
			      &pcm1862_cfg_##inst, POST_KERNEL,                 \
			      CONFIG_I2C_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(PCM1862_INIT)
