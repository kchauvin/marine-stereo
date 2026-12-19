/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT nxp_tef6686

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/emul.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/i2c_emul.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/byteorder.h>
#include <marine_stereo/drivers/tef6686.h>
#include "tef6686_regs.h"

LOG_MODULE_REGISTER(emul_tef6686, CONFIG_LOG_DEFAULT_LEVEL);

struct sim_station {
	uint32_t freq_khz;
	uint8_t rssi;
	bool stereo;
	const char *ps;
	const char *rt;
};

static const struct sim_station sim_stations[] = {
	{ 88500U,  78U, true,  "KPLU-FM", "Public Jazz & Harbor Weather" },
	{ 91300U,  82U, true,  "MAR-NPR", "Coastal Maritime Report" },
	{ 98500U,  92U, true,  "BAYWAVE", "Open Marine Classic Rock" },
	{ 103700U, 86U, true,  "MTN-FM ", "Pacific Northwest Hits" },
	{ 107700U, 74U, true,  "PORT107", "Marina Acoustic Sessions" },
};

struct tef6686_emul_data {
	uint32_t freq_khz;
	uint8_t rssi;
	bool stereo;
	char rds_ps[9];
	char rds_rt[65];
	uint8_t cur_reg;
};

struct tef6686_emul_cfg {
	uint16_t addr;
};

static void tef_update_station_metadata(struct tef6686_emul_data *data)
{
	memset(data->rds_ps, 0, sizeof(data->rds_ps));
	memset(data->rds_rt, 0, sizeof(data->rds_rt));

	for (size_t i = 0; i < ARRAY_SIZE(sim_stations); i++) {
		if (sim_stations[i].freq_khz == data->freq_khz) {
			data->rssi = sim_stations[i].rssi;
			data->stereo = sim_stations[i].stereo;
			strncpy(data->rds_ps, sim_stations[i].ps, sizeof(data->rds_ps) - 1U);
			strncpy(data->rds_rt, sim_stations[i].rt, sizeof(data->rds_rt) - 1U);
			return;
		}
	}

	/* Weak inter-station static */
	data->rssi = 18U;
	data->stereo = false;
	strcpy(data->rds_ps, "");
	strcpy(data->rds_rt, "No RDS Signal");
}

static void tef_seek(struct tef6686_emul_data *data, bool up)
{
	size_t n = ARRAY_SIZE(sim_stations);

	if (up) {
		for (size_t i = 0; i < n; i++) {
			if (sim_stations[i].freq_khz > data->freq_khz) {
				data->freq_khz = sim_stations[i].freq_khz;
				tef_update_station_metadata(data);
				return;
			}
		}
		data->freq_khz = sim_stations[0].freq_khz;
	} else {
		for (size_t i = n; i > 0U; i--) {
			if (sim_stations[i - 1U].freq_khz < data->freq_khz) {
				data->freq_khz = sim_stations[i - 1U].freq_khz;
				tef_update_station_metadata(data);
				return;
			}
		}
		data->freq_khz = sim_stations[n - 1U].freq_khz;
	}
	tef_update_station_metadata(data);
}

static void tef_read_reg(const struct tef6686_emul_data *data, uint8_t reg,
			 uint8_t *buf, uint32_t len)
{
	memset(buf, 0, len);
	if (reg == TEF6686_REG_STATUS) {
		uint8_t raw[4];

		sys_put_be16((uint16_t)(data->freq_khz / 10U), &raw[0]);
		raw[2] = data->rssi;
		raw[3] = data->stereo ? TEF6686_STATUS_STEREO : 0x00U;
		memcpy(buf, raw, MIN(len, sizeof(raw)));
	} else if (reg == TEF6686_REG_RDS_PS) {
		memcpy(buf, data->rds_ps, MIN(len, sizeof(data->rds_ps)));
	} else if (reg == TEF6686_REG_RDS_RT) {
		memcpy(buf, data->rds_rt, MIN(len, sizeof(data->rds_rt)));
	}
}

static int tef6686_emul_transfer(const struct emul *target, struct i2c_msg *msgs,
				 int num_msgs, int addr)
{
	struct tef6686_emul_data *data = target->data;
	const struct tef6686_emul_cfg *cfg = target->cfg;

	if (addr != cfg->addr) {
		return -EIO;
	}

	if (num_msgs == 1 && (msgs[0].flags & I2C_MSG_READ) == 0U) {
		if (msgs[0].len == 3U && msgs[0].buf[0] == TEF6686_CMD_TUNE) {
			uint32_t freq_khz = (uint32_t)sys_get_be16(&msgs[0].buf[1]) * 10U;

			if (freq_khz < TEF6686_FM_MIN_KHZ || freq_khz > TEF6686_FM_MAX_KHZ) {
				return -EINVAL;
			}
			data->freq_khz = freq_khz;
			tef_update_station_metadata(data);
			return 0;
		}
		if (msgs[0].len == 2U && msgs[0].buf[0] == TEF6686_CMD_SEEK) {
			tef_seek(data, msgs[0].buf[1] != 0U);
			return 0;
		}
		if (msgs[0].len >= 1U) {
			data->cur_reg = msgs[0].buf[0];
			return 0;
		}
		return -EIO;
	}

	if (num_msgs == 2 && (msgs[0].flags & I2C_MSG_READ) == 0U &&
	    (msgs[1].flags & I2C_MSG_READ) != 0U && msgs[0].len >= 1U) {
		data->cur_reg = msgs[0].buf[0];
		tef_read_reg(data, data->cur_reg, msgs[1].buf, msgs[1].len);
		return 0;
	}

	return -EIO;
}

static const struct i2c_emul_api tef6686_emul_api = {
	.transfer = tef6686_emul_transfer,
};

static int emul_tef6686_init(const struct emul *target, const struct device *parent)
{
	struct tef6686_emul_data *data = target->data;

	ARG_UNUSED(parent);
	memset(data, 0, sizeof(*data));
	data->freq_khz = 98500U;
	tef_update_station_metadata(data);
	return 0;
}

#define TEF6686_EMUL_INIT(n)                                                    \
	static struct tef6686_emul_data tef6686_emul_data_##n;                  \
	static const struct tef6686_emul_cfg tef6686_emul_cfg_##n = {           \
		.addr = DT_INST_REG_ADDR(n),                                    \
	};                                                                      \
	EMUL_DT_INST_DEFINE(n, emul_tef6686_init, &tef6686_emul_data_##n,       \
			    &tef6686_emul_cfg_##n, &tef6686_emul_api, NULL)

DT_INST_FOREACH_STATUS_OKAY(TEF6686_EMUL_INIT)
