/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * NXP TEF6686HN/V205 (Lithio) I2C emulator speaking the real binary RPC protocol
 * and emitting genuine RDS Group 0A (PS) and Group 2A (RT) blocks.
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
	{ 88500U,  78U, true,  "KPLU-FM ", "Public Jazz & Harbor Weather" },
	{ 91300U,  82U, true,  "MAR-NPR ", "Coastal Maritime Report" },
	{ 98500U,  92U, true,  "BAYWAVE ", "Open Marine Classic Rock" },
	{ 103700U, 86U, true,  "MTN-FM  ", "Pacific Northwest Hits" },
	{ 107700U, 74U, true,  "PORT107 ", "Marina Acoustic Sessions" },
};

#define RDS_QUEUE_MAX 24U

struct rds_group {
	uint16_t b;
	uint16_t c;
	uint16_t d;
};

struct tef6686_emul_data {
	uint32_t freq_khz;
	uint8_t rssi;
	bool stereo;
	struct rds_group rds_q[RDS_QUEUE_MAX];
	size_t rds_count;
	size_t rds_idx;
};

struct tef6686_emul_cfg {
	uint16_t addr;
};

static void tef_queue_rds_station(struct tef6686_emul_data *data, const char *ps, const char *rt)
{
	char ps_pad[8];
	size_t rt_len = strlen(rt);

	data->rds_count = 0U;
	data->rds_idx = 0U;

	memset(ps_pad, ' ', sizeof(ps_pad));
	memcpy(ps_pad, ps, MIN(8U, strlen(ps)));

	/* Emit 4x Group 0A frames carrying the 8-char PS name */
	for (uint16_t seg = 0; seg < 4U && data->rds_count < RDS_QUEUE_MAX; seg++) {
		struct rds_group *g = &data->rds_q[data->rds_count++];

		g->b = (0U << 12) | seg;
		g->c = 0x0000U;
		g->d = ((uint16_t)(uint8_t)ps_pad[seg * 2U] << 8) |
		       (uint16_t)(uint8_t)ps_pad[seg * 2U + 1U];
	}

	/* Emit Group 2A frames carrying up to 64-char RadioText */
	size_t num_2a = (rt_len + 3U) / 4U;

	if (num_2a > 16U) {
		num_2a = 16U;
	}
	for (uint16_t seg = 0; seg < num_2a && data->rds_count < RDS_QUEUE_MAX; seg++) {
		struct rds_group *g = &data->rds_q[data->rds_count++];
		char c[4] = { '\r', '\r', '\r', '\r' };

		for (int i = 0; i < 4; i++) {
			size_t pos = (size_t)seg * 4U + (size_t)i;

			if (pos < rt_len) {
				c[i] = rt[pos];
			} else if (pos == rt_len) {
				c[i] = '\r';
				break;
			}
		}
		g->b = (2U << 12) | seg;
		g->c = ((uint16_t)(uint8_t)c[0] << 8) | (uint16_t)(uint8_t)c[1];
		g->d = ((uint16_t)(uint8_t)c[2] << 8) | (uint16_t)(uint8_t)c[3];
	}
}

static void tef_update_station_metadata(struct tef6686_emul_data *data)
{
	for (size_t i = 0; i < ARRAY_SIZE(sim_stations); i++) {
		if (sim_stations[i].freq_khz == data->freq_khz) {
			data->rssi = sim_stations[i].rssi;
			data->stereo = sim_stations[i].stereo;
			tef_queue_rds_station(data, sim_stations[i].ps, sim_stations[i].rt);
			return;
		}
	}

	data->rssi = 18U;
	data->stereo = false;
	tef_queue_rds_station(data, "        ", "No RDS Signal");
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

static int tef6686_emul_transfer(const struct emul *target, struct i2c_msg *msgs,
				 int num_msgs, int addr)
{
	struct tef6686_emul_data *data = target->data;
	const struct tef6686_emul_cfg *cfg = target->cfg;

	if (addr != cfg->addr) {
		return -EIO;
	}

	/* Lithio write command: [mod, cmd, index, params...] */
	if (num_msgs == 1 && (msgs[0].flags & I2C_MSG_READ) == 0U && msgs[0].len >= 3U) {
		uint8_t mod = msgs[0].buf[0];
		uint8_t cmd = msgs[0].buf[1];

		if (mod == TEF6686_MOD_FM && cmd == TEF6686_FM_TUNE_TO && msgs[0].len >= 7U) {
			uint16_t mode = sys_get_be16(&msgs[0].buf[3]);
			uint16_t param = sys_get_be16(&msgs[0].buf[5]);

			if (mode == TEF6686_TUNE_MODE_SEARCH) {
				tef_seek(data, param != 0U);
				return 0;
			}
			uint32_t freq_khz = (uint32_t)param * 10U;

			if (freq_khz < TEF6686_FM_MIN_KHZ || freq_khz > TEF6686_FM_MAX_KHZ) {
				return -EINVAL;
			}
			data->freq_khz = freq_khz;
			tef_update_station_metadata(data);
			return 0;
		}
		return 0;
	}

	/* Lithio read command: write [mod, cmd, index], read 2*N bytes */
	if (num_msgs == 2 && (msgs[0].flags & I2C_MSG_READ) == 0U &&
	    (msgs[1].flags & I2C_MSG_READ) != 0U && msgs[0].len >= 3U) {
		uint8_t mod = msgs[0].buf[0];
		uint8_t cmd = msgs[0].buf[1];
		uint8_t *out = msgs[1].buf;
		uint32_t len = msgs[1].len;

		memset(out, 0, len);

		if (mod == TEF6686_MOD_APPL && cmd == TEF6686_APPL_GET_OP_STATUS && len >= 2U) {
			sys_put_be16(TEF6686_OP_ACTIVE, out);
			return 0;
		}
		if (mod == TEF6686_MOD_FM && cmd == TEF6686_FM_GET_QUALITY && len >= 14U) {
			sys_put_be16(0U, &out[0]);                            /* status */
			sys_put_be16((uint16_t)data->rssi * 10U, &out[2]);    /* level */
			sys_put_be16(0U, &out[4]);                            /* usn */
			sys_put_be16(0U, &out[6]);                            /* wam */
			sys_put_be16((uint16_t)(data->freq_khz / 10U), &out[8]); /* freq helper */
			sys_put_be16(150U, &out[10]);                         /* bw */
			sys_put_be16(data->stereo ? TEF6686_QUAL_STEREO : 0U, &out[12]);
			return 0;
		}
		if (mod == TEF6686_MOD_FM &&
		    (cmd == TEF6686_FM_GET_RDS_DATA || cmd == TEF6686_FM_GET_RDS_STATUS) &&
		    len >= 12U) {
			if (data->rds_idx < data->rds_count) {
				const struct rds_group *g = &data->rds_q[data->rds_idx++];

				sys_put_be16(TEF6686_RDS_DATA_AVAIL | TEF6686_RDS_SYNC, &out[0]);
				sys_put_be16(0x4001U, &out[2]); /* PI */
				sys_put_be16(g->b, &out[4]);
				sys_put_be16(g->c, &out[6]);
				sys_put_be16(g->d, &out[8]);
				sys_put_be16(0U, &out[10]);     /* no errors */
			} else {
				sys_put_be16(TEF6686_RDS_SYNC, &out[0]);
			}
			return 0;
		}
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
