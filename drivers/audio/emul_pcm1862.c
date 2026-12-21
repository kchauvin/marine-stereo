/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT ti_pcm1862

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/emul.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/i2c_emul.h>
#include <marine_stereo/drivers/pcm1862.h>
#include "pcm1862_regs.h"

struct pcm1862_emul_data {
	uint8_t regs[128];
	uint8_t cur_reg;
	uint8_t cur_page;
};

struct pcm1862_emul_cfg {
	uint16_t addr;
};

static void pcm1862_emul_reset(struct pcm1862_emul_data *data)
{
	memset(data->regs, 0, sizeof(data->regs));
	data->cur_page = 0x00U;
	data->regs[PCM1862_REG_SUPPLY_STATUS] =
		PCM1862_SUPPLY_DVDD | PCM1862_SUPPLY_AVDD | PCM1862_SUPPLY_LDO;
}

static int pcm1862_emul_transfer(const struct emul *target, struct i2c_msg *msgs,
				 int num_msgs, int addr)
{
	struct pcm1862_emul_data *data = target->data;
	const struct pcm1862_emul_cfg *cfg = target->cfg;

	if (addr != cfg->addr) {
		return -EIO;
	}

	if (num_msgs == 1) {
		if ((msgs[0].flags & I2C_MSG_READ) != 0U) {
			for (uint32_t i = 0; i < msgs[0].len; i++) {
				msgs[0].buf[i] = data->regs[(data->cur_reg + i) & 0x7FU];
			}
			return 0;
		}
		if (msgs[0].len < 1U) {
			return -EIO;
		}
		data->cur_reg = msgs[0].buf[0] & 0x7FU;
		for (uint32_t i = 1; i < msgs[0].len; i++) {
			uint8_t r = (uint8_t)((data->cur_reg + i - 1U) & 0x7FU);
			uint8_t v = msgs[0].buf[i];

			if (r == PCM1862_REG_PAGE) {
				if (v == PCM1862_PAGE_RESET_VAL) {
					pcm1862_emul_reset(data);
				} else {
					data->cur_page = v;
					data->regs[r] = v;
				}
			} else if (data->cur_page == 0x00U && r != PCM1862_REG_SUPPLY_STATUS) {
				data->regs[r] = v;
			}
		}
		return 0;
	}

	if (num_msgs == 2 && (msgs[0].flags & I2C_MSG_READ) == 0U &&
	    (msgs[1].flags & I2C_MSG_READ) != 0U && msgs[0].len >= 1U) {
		data->cur_reg = msgs[0].buf[0] & 0x7FU;
		for (uint32_t i = 0; i < msgs[1].len; i++) {
			msgs[1].buf[i] = data->regs[(data->cur_reg + i) & 0x7FU];
		}
		return 0;
	}

	return -EIO;
}

int emul_pcm1862_get_reg(const struct emul *target, uint8_t reg, uint8_t *val)
{
	struct pcm1862_emul_data *data;

	if (target == NULL || val == NULL) {
		return -EINVAL;
	}
	data = target->data;
	*val = data->regs[reg & 0x7FU];
	return 0;
}

static const struct i2c_emul_api pcm1862_emul_api = {
	.transfer = pcm1862_emul_transfer,
};

static int emul_pcm1862_init(const struct emul *target, const struct device *parent)
{
	struct pcm1862_emul_data *data = target->data;

	ARG_UNUSED(parent);
	data->cur_reg = 0U;
	pcm1862_emul_reset(data);
	return 0;
}

#define PCM1862_EMUL_INIT(n)                                                    \
	static struct pcm1862_emul_data pcm1862_emul_data_##n;                  \
	static const struct pcm1862_emul_cfg pcm1862_emul_cfg_##n = {           \
		.addr = DT_INST_REG_ADDR(n),                                    \
	};                                                                      \
	EMUL_DT_INST_DEFINE(n, emul_pcm1862_init, &pcm1862_emul_data_##n,       \
			    &pcm1862_emul_cfg_##n, &pcm1862_emul_api, NULL)

DT_INST_FOREACH_STATUS_OKAY(PCM1862_EMUL_INIT)
