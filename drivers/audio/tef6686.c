/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT nxp_tef6686

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/byteorder.h>
#include <marine_stereo/drivers/tef6686.h>
#include "tef6686_regs.h"

LOG_MODULE_REGISTER(tef6686, CONFIG_LOG_DEFAULT_LEVEL);

struct tef6686_config {
	struct i2c_dt_spec i2c;
	struct gpio_dt_spec reset_gpio;
};

int tef6686_tune_fm_khz(const struct device *dev, uint32_t freq_khz)
{
	const struct tef6686_config *cfg = dev->config;
	uint16_t freq_10khz;
	uint8_t cmd[3];

	if (freq_khz < TEF6686_FM_MIN_KHZ || freq_khz > TEF6686_FM_MAX_KHZ) {
		return -EINVAL;
	}

	freq_10khz = (uint16_t)(freq_khz / 10U);
	cmd[0] = TEF6686_CMD_TUNE;
	sys_put_be16(freq_10khz, &cmd[1]);

	return i2c_write_dt(&cfg->i2c, cmd, sizeof(cmd));
}

int tef6686_seek(const struct device *dev, bool up, uint32_t *found_khz)
{
	const struct tef6686_config *cfg = dev->config;
	uint8_t cmd[2] = { TEF6686_CMD_SEEK, up ? 1U : 0U };
	struct tef6686_status st;
	int ret;

	ret = i2c_write_dt(&cfg->i2c, cmd, sizeof(cmd));
	if (ret < 0) {
		return ret;
	}

	if (found_khz != NULL) {
		ret = tef6686_get_status(dev, &st);
		if (ret < 0) {
			return ret;
		}
		*found_khz = st.freq_khz;
	}

	return 0;
}

int tef6686_get_status(const struct device *dev, struct tef6686_status *st)
{
	const struct tef6686_config *cfg = dev->config;
	uint8_t reg;
	uint8_t raw[4];
	int ret;

	if (st == NULL) {
		return -EINVAL;
	}

	memset(st, 0, sizeof(*st));

	reg = TEF6686_REG_STATUS;
	ret = i2c_write_read_dt(&cfg->i2c, &reg, 1, raw, sizeof(raw));
	if (ret < 0) {
		return ret;
	}

	st->freq_khz = (uint32_t)sys_get_be16(&raw[0]) * 10U;
	st->rssi = raw[2];
	st->stereo = (raw[3] & TEF6686_STATUS_STEREO) != 0U;

	reg = TEF6686_REG_RDS_PS;
	ret = i2c_write_read_dt(&cfg->i2c, &reg, 1, st->rds_ps, sizeof(st->rds_ps));
	if (ret < 0) {
		return ret;
	}
	st->rds_ps[sizeof(st->rds_ps) - 1U] = '\0';

	reg = TEF6686_REG_RDS_RT;
	ret = i2c_write_read_dt(&cfg->i2c, &reg, 1, st->rds_rt, sizeof(st->rds_rt));
	if (ret < 0) {
		return ret;
	}
	st->rds_rt[sizeof(st->rds_rt) - 1U] = '\0';

	return 0;
}

static int tef6686_init(const struct device *dev)
{
	const struct tef6686_config *cfg = dev->config;

	if (!i2c_is_ready_dt(&cfg->i2c)) {
		LOG_ERR("I2C bus %s not ready", cfg->i2c.bus->name);
		return -ENODEV;
	}

	if (cfg->reset_gpio.port != NULL && gpio_is_ready_dt(&cfg->reset_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->reset_gpio, GPIO_OUTPUT_INACTIVE);
	}

	LOG_INF("TEF6686HN/V205 ready at I2C 0x%02x", cfg->i2c.addr);
	return 0;
}

#define TEF6686_INIT(inst)                                                      \
	static const struct tef6686_config tef6686_cfg_##inst = {               \
		.i2c = I2C_DT_SPEC_INST_GET(inst),                              \
		.reset_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, reset_gpios, {0}), \
	};                                                                      \
	DEVICE_DT_INST_DEFINE(inst, tef6686_init, NULL, NULL,                   \
			      &tef6686_cfg_##inst, POST_KERNEL,                 \
			      CONFIG_I2C_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(TEF6686_INIT)
