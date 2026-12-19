/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT ti_tas6584

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/emul.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/i2c_emul.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/tas6584.h>
#include "tas6584_regs.h"

LOG_MODULE_REGISTER(emul_tas6584, CONFIG_LOG_DEFAULT_LEVEL);

struct tas6584_emul_data {
	uint8_t regs[128];
	uint8_t cur_reg;
};

struct tas6584_emul_cfg {
	uint16_t addr;
};

static int tas6584_emul_transfer(const struct emul *target, struct i2c_msg *msgs,
				 int num_msgs, int addr)
{
	struct tas6584_emul_data *data = target->data;
	const struct tas6584_emul_cfg *cfg = target->cfg;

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

			if (r != TAS6584_REG_DEVICE_ID) {
				data->regs[r] = msgs[0].buf[i];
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

int emul_tas6584_get_reg(const struct emul *target, uint8_t reg, uint8_t *val)
{
	struct tas6584_emul_data *data;

	if (target == NULL || val == NULL) {
		return -EINVAL;
	}
	data = target->data;
	*val = data->regs[reg & 0x7FU];
	return 0;
}

int emul_tas6584_inject_fault(const struct emul *target, uint8_t fault_mask)
{
	struct tas6584_emul_data *data;

	if (target == NULL) {
		return -EINVAL;
	}
	data = target->data;
	data->regs[TAS6584_REG_FAULT_STATUS] = fault_mask;
	return 0;
}

static const struct i2c_emul_api tas6584_emul_api = {
	.transfer = tas6584_emul_transfer,
};

static int emul_tas6584_init(const struct emul *target, const struct device *parent)
{
	struct tas6584_emul_data *data = target->data;

	ARG_UNUSED(parent);
	memset(data, 0, sizeof(*data));
	data->regs[TAS6584_REG_DEVICE_ID] = TAS6584_DEVICE_ID_VAL;
	data->regs[TAS6584_REG_MUTE] = TAS6584_MUTE_ALL_MASK;
	return 0;
}

#define TAS6584_EMUL_INIT(n)                                                    \
	static struct tas6584_emul_data tas6584_emul_data_##n;                  \
	static const struct tas6584_emul_cfg tas6584_emul_cfg_##n = {           \
		.addr = DT_INST_REG_ADDR(n),                                    \
	};                                                                      \
	EMUL_DT_INST_DEFINE(n, emul_tas6584_init, &tas6584_emul_data_##n,       \
			    &tas6584_emul_cfg_##n, &tas6584_emul_api, NULL)

DT_INST_FOREACH_STATUS_OKAY(TAS6584_EMUL_INIT)
