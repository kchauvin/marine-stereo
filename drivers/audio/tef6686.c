/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * NXP TEF6686HN/V205 (Lithio) FM+RDS tuner driver.
 * Implements the Lithio binary I2C RPC protocol (APPL / FM / AUDIO modules)
 * and decodes RDS Group 0A/0B (PS) and Group 2A/2B (RT) blocks.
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
	uint32_t default_freq_khz;
	uint32_t fm_min_khz;
	uint32_t fm_max_khz;
	uint16_t fm_step_khz;
	bool rds_enabled;
};

struct tef6686_data {
	uint32_t last_freq_khz;
	char rds_ps[9];
	char rds_rt[65];
};

static int tef_set_cmd(const struct tef6686_config *cfg, uint8_t mod, uint8_t cmd,
		       uint8_t index, const uint16_t *params, size_t nparams)
{
	uint8_t buf[3 + 8 * 2];

	if (nparams > 8U) {
		return -EINVAL;
	}
	buf[0] = mod;
	buf[1] = cmd;
	buf[2] = index;
	for (size_t i = 0; i < nparams; i++) {
		sys_put_be16(params[i], &buf[3U + i * 2U]);
	}
	return i2c_write_dt(&cfg->i2c, buf, (uint32_t)(3U + nparams * 2U));
}

static int tef_get_cmd(const struct tef6686_config *cfg, uint8_t mod, uint8_t cmd,
		       uint8_t index, uint16_t *words, size_t nwords)
{
	uint8_t req[3] = { mod, cmd, index };
	uint8_t raw[8 * 2];
	int ret;

	if (nwords > 8U) {
		return -EINVAL;
	}
	ret = i2c_write_read_dt(&cfg->i2c, req, sizeof(req), raw, (uint32_t)(nwords * 2U));
	if (ret < 0) {
		return ret;
	}
	for (size_t i = 0; i < nwords; i++) {
		words[i] = sys_get_be16(&raw[i * 2U]);
	}
	return 0;
}

static void tef_decode_rds_group(struct tef6686_data *data, const uint16_t rds[6])
{
	uint16_t status = rds[0];
	uint16_t b = rds[2];
	uint16_t c = rds[3];
	uint16_t d = rds[4];
	uint8_t gtype;
	bool ver_b;

	if ((status & TEF6686_RDS_DATA_AVAIL) == 0U) {
		return;
	}
	gtype = (uint8_t)((b >> 12) & 0x0FU);
	ver_b = (b & BIT(11)) != 0U;

	if (gtype == 0U) {
		/* Group 0A/0B: Program Service Name (2 chars per group in block D) */
		uint8_t seg = (uint8_t)(b & 0x03U);
		char c0 = (char)((d >> 8) & 0x7FU);
		char c1 = (char)(d & 0x7FU);

		data->rds_ps[seg * 2U] = (c0 >= 0x20 && c0 < 0x7F) ? c0 : ' ';
		data->rds_ps[seg * 2U + 1U] = (c1 >= 0x20 && c1 < 0x7F) ? c1 : ' ';
		data->rds_ps[8] = '\0';
	} else if (gtype == 2U && !ver_b) {
		/* Group 2A: RadioText (4 chars per group across blocks C and D) */
		uint8_t seg = (uint8_t)(b & 0x0FU);
		char chars[4] = {
			(char)((c >> 8) & 0x7FU),
			(char)(c & 0x7FU),
			(char)((d >> 8) & 0x7FU),
			(char)(d & 0x7FU),
		};
		for (int i = 0; i < 4; i++) {
			size_t pos = (size_t)seg * 4U + (size_t)i;

			if (pos >= sizeof(data->rds_rt) - 1U) {
				break;
			}
			if (chars[i] == '\r' || chars[i] == '\0') {
				data->rds_rt[pos] = '\0';
				break;
			}
			data->rds_rt[pos] = (chars[i] >= 0x20 && chars[i] < 0x7F) ? chars[i] : ' ';
		}
		data->rds_rt[sizeof(data->rds_rt) - 1U] = '\0';
	}
}

int tef6686_tune_fm_khz(const struct device *dev, uint32_t freq_khz)
{
	const struct tef6686_config *cfg = dev->config;
	struct tef6686_data *data = dev->data;
	uint16_t params[2];
	int ret;

	if (freq_khz < cfg->fm_min_khz || freq_khz > cfg->fm_max_khz) {
		return -EINVAL;
	}

	params[0] = TEF6686_TUNE_MODE_PRESET;
	params[1] = (uint16_t)(freq_khz / 10U);
	ret = tef_set_cmd(cfg, TEF6686_MOD_FM, TEF6686_FM_TUNE_TO, 1U, params, 2U);
	if (ret < 0) {
		return ret;
	}

	data->last_freq_khz = freq_khz;
	memset(data->rds_ps, 0, sizeof(data->rds_ps));
	memset(data->rds_rt, 0, sizeof(data->rds_rt));
	return 0;
}

int tef6686_seek(const struct device *dev, bool up, uint32_t *found_khz)
{
	const struct tef6686_config *cfg = dev->config;
	struct tef6686_data *data = dev->data;
	uint16_t params[2] = { TEF6686_TUNE_MODE_SEARCH, up ? 1U : 0U };
	struct tef6686_status st;
	int ret;

	ret = tef_set_cmd(cfg, TEF6686_MOD_FM, TEF6686_FM_TUNE_TO, 1U, params, 2U);
	if (ret < 0) {
		return ret;
	}

	memset(data->rds_ps, 0, sizeof(data->rds_ps));
	memset(data->rds_rt, 0, sizeof(data->rds_rt));

	ret = tef6686_get_status(dev, &st);
	if (ret < 0) {
		return ret;
	}
	if (found_khz != NULL) {
		*found_khz = st.freq_khz;
	}
	return 0;
}

int tef6686_get_status(const struct device *dev, struct tef6686_status *st)
{
	const struct tef6686_config *cfg = dev->config;
	struct tef6686_data *data = dev->data;
	uint16_t qual[7] = {0};
	uint16_t rds[6] = {0};
	int ret;

	if (st == NULL) {
		return -EINVAL;
	}

	memset(st, 0, sizeof(*st));

	ret = tef_get_cmd(cfg, TEF6686_MOD_FM, TEF6686_FM_GET_QUALITY, 1U, qual, 7U);
	if (ret < 0) {
		return ret;
	}

	if (qual[4] >= (cfg->fm_min_khz / 10U) && qual[4] <= (cfg->fm_max_khz / 10U)) {
		data->last_freq_khz = (uint32_t)qual[4] * 10U;
	}
	st->freq_khz = data->last_freq_khz;
	st->rssi = (uint8_t)MIN(255, MAX(0, (int16_t)qual[1] / 10));
	st->stereo = (qual[6] & TEF6686_QUAL_STEREO) != 0U;

	if (cfg->rds_enabled) {
		for (int i = 0; i < 20; i++) {
			ret = tef_get_cmd(cfg, TEF6686_MOD_FM, TEF6686_FM_GET_RDS_DATA,
					  1U, rds, 6U);
			if (ret < 0 || (rds[0] & TEF6686_RDS_DATA_AVAIL) == 0U) {
				break;
			}
			tef_decode_rds_group(data, rds);
		}
	}

	memcpy(st->rds_ps, data->rds_ps, sizeof(st->rds_ps));
	st->rds_ps[sizeof(st->rds_ps) - 1U] = '\0';
	for (int i = (int)strlen(st->rds_ps) - 1; i >= 0 && st->rds_ps[i] == ' '; i--) {
		st->rds_ps[i] = '\0';
	}
	memcpy(st->rds_rt, data->rds_rt, sizeof(st->rds_rt));
	st->rds_rt[sizeof(st->rds_rt) - 1U] = '\0';

	return 0;
}

static int tef6686_init(const struct device *dev)
{
	const struct tef6686_config *cfg = dev->config;
	struct tef6686_data *data = dev->data;
	uint16_t op_status = 0U;
	uint16_t rds_params[3] = {
		cfg->rds_enabled ? TEF6686_RDS_MODE_DECODER : TEF6686_RDS_MODE_OFF,
		1U,
		0U,
	};
	int ret;

	if (!i2c_is_ready_dt(&cfg->i2c)) {
		LOG_ERR("I2C bus %s not ready", cfg->i2c.bus->name);
		return -ENODEV;
	}

	if (cfg->reset_gpio.port != NULL && gpio_is_ready_dt(&cfg->reset_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->reset_gpio, GPIO_OUTPUT_INACTIVE);
	}

	data->last_freq_khz = cfg->default_freq_khz;

	ret = tef_get_cmd(cfg, TEF6686_MOD_APPL, TEF6686_APPL_GET_OP_STATUS, 1U, &op_status, 1U);
	if (ret < 0) {
		LOG_ERR("TEF6686 APPL_Get_Operation_Status failed at 0x%02x: %d",
			cfg->i2c.addr, ret);
		return ret;
	}

	if (op_status == TEF6686_OP_BOOT) {
		LOG_WRN("TEF6686 in BOOT state; NXP Lithio patch blob required for cold silicon");
	} else {
		(void)tef_set_cmd(cfg, TEF6686_MOD_FM, TEF6686_FM_SET_RDS, 1U, rds_params, 3U);
	}

	LOG_INF("TEF6686HN/V205 ready at I2C 0x%02x (op=%u band=%u-%u step=%u kHz rds=%d)",
		cfg->i2c.addr, op_status, cfg->fm_min_khz, cfg->fm_max_khz,
		cfg->fm_step_khz, cfg->rds_enabled ? 1 : 0);
	return 0;
}

#define TEF6686_INIT(inst)                                                      \
	static struct tef6686_data tef6686_data_##inst;                         \
	static const struct tef6686_config tef6686_cfg_##inst = {               \
		.i2c = I2C_DT_SPEC_INST_GET(inst),                              \
		.reset_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, reset_gpios, {0}), \
		.default_freq_khz = DT_INST_PROP(inst, default_freq_khz),       \
		.fm_min_khz = DT_INST_PROP(inst, fm_min_khz),                   \
		.fm_max_khz = DT_INST_PROP(inst, fm_max_khz),                   \
		.fm_step_khz = DT_INST_PROP(inst, fm_step_khz),                 \
		.rds_enabled = DT_INST_PROP(inst, rds_enabled),                 \
	};                                                                      \
	DEVICE_DT_INST_DEFINE(inst, tef6686_init, NULL, &tef6686_data_##inst,   \
			      &tef6686_cfg_##inst, POST_KERNEL,                 \
			      CONFIG_I2C_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(TEF6686_INIT)
