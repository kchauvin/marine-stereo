/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Texas Instruments PCM1862 2-channel 192 kHz stereo audio ADC driver.
 * Register map verified against TI SLAS831 / Linux sound/soc/codecs/pcm186x.h.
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

static int pcm1862_select_page(const struct pcm1862_config *cfg, uint8_t page)
{
	return i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PAGE, page);
}

int pcm1862_set_gain_db(const struct device *dev, int8_t gain_db)
{
	const struct pcm1862_config *cfg = dev->config;
	uint8_t val;
	int ret;

	if (gain_db < PCM1862_GAIN_MIN_DB || gain_db > PCM1862_GAIN_MAX_DB) {
		return -EINVAL;
	}

	ret = pcm1862_select_page(cfg, 0x00U);
	if (ret < 0) {
		return ret;
	}

	/* PCM186x PGA encoding: 0.5 dB/step signed two's complement */
	val = (uint8_t)(int8_t)(gain_db * 2);
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PGA_VAL_CH1_L, val);
	if (ret < 0) {
		return ret;
	}
	return i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PGA_VAL_CH1_R, val);
}

int pcm1862_get_gain_db(const struct device *dev, int8_t *gain_db)
{
	const struct pcm1862_config *cfg = dev->config;
	uint8_t val = 0U;
	int ret;

	if (gain_db == NULL) {
		return -EINVAL;
	}

	ret = pcm1862_select_page(cfg, 0x00U);
	if (ret < 0) {
		return ret;
	}

	ret = i2c_reg_read_byte_dt(&cfg->i2c, PCM1862_REG_PGA_VAL_CH1_L, &val);
	if (ret < 0) {
		return ret;
	}

	*gain_db = (int8_t)((int8_t)val / 2);
	return 0;
}

int pcm1862_set_mute(const struct device *dev, bool muted)
{
	const struct pcm1862_config *cfg = dev->config;
	int ret;

	ret = pcm1862_select_page(cfg, 0x00U);
	if (ret < 0) {
		return ret;
	}

	return i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_FILTER_MUTE_CTRL,
				     muted ? PCM1862_MUTE_CH1_ALL : 0x00U);
}

static int pcm1862_init(const struct device *dev)
{
	const struct pcm1862_config *cfg = dev->config;
	uint8_t supply = 0U;
	int ret;

	if (!i2c_is_ready_dt(&cfg->i2c)) {
		LOG_ERR("I2C bus %s not ready", cfg->i2c.bus->name);
		return -ENODEV;
	}

	if (cfg->int_gpio.port != NULL && gpio_is_ready_dt(&cfg->int_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->int_gpio, GPIO_INPUT);
	}

	/* Ensure Page 0, soft-reset device to known defaults */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PAGE, PCM1862_PAGE_RESET_VAL);
	if (ret < 0) {
		LOG_ERR("PCM1862 reset failed at 0x%02x: %d", cfg->i2c.addr, ret);
		return ret;
	}
	ret = pcm1862_select_page(cfg, 0x00U);
	if (ret < 0) {
		return ret;
	}

	/* Enable smooth PGA ramping and zero-crossing detection to avoid pops */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PGA_CTRL,
				    PCM1862_PGA_CTRL_SMOOTH | PCM1862_PGA_CTRL_ZC);
	if (ret < 0) {
		return ret;
	}

	/* Select single-ended VIN1 (Aux Line-In L/R) */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_ADC1_INPUT_SEL_L,
				    PCM1862_INPUT_SE_VIN1);
	if (ret < 0) {
		return ret;
	}
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_ADC1_INPUT_SEL_R,
				    PCM1862_INPUT_SE_VIN1);
	if (ret < 0) {
		return ret;
	}

	/* Configure serial audio port: 24-bit I2S slave, auto clock detection */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_PCM_CFG,
				    PCM1862_PCM_CFG_TX_WLEN_24 | PCM1862_PCM_CFG_FMT_I2S);
	if (ret < 0) {
		return ret;
	}
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_CLK_CTRL,
				    PCM1862_CLK_CTRL_CLKDET_EN);
	if (ret < 0) {
		return ret;
	}

	/* Active power state (exit standby/sleep/power-down) */
	ret = i2c_reg_write_byte_dt(&cfg->i2c, PCM1862_REG_POWER_CTRL, 0x00U);
	if (ret < 0) {
		return ret;
	}

	(void)i2c_reg_read_byte_dt(&cfg->i2c, PCM1862_REG_SUPPLY_STATUS, &supply);
	LOG_INF("PCM1862 ADC ready at I2C 0x%02x (24-bit I2S, VIN1, supply=0x%02x)",
		cfg->i2c.addr, supply);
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
