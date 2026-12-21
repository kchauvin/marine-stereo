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

static void tas6584_emul_reset(struct tas6584_emul_data *data)
{
	memset(data->regs, 0, sizeof(data->regs));
	data->regs[TAS6584_REG_CH_STATE_CTRL] = TAS6584_ALL_STATE_HIZ;
	data->regs[TAS6584_REG_CHANNEL_STATE] = TAS6584_ALL_STATE_HIZ;
}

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
			uint8_t v = msgs[0].buf[i];

			if (r == TAS6584_REG_MODE_CTRL && (v & TAS6584_MODE_RESET) != 0U) {
				tas6584_emul_reset(data);
				continue;
			}
			if (r == TAS6584_REG_MISC_CTRL3 && (v & TAS6584_MISC3_CLEAR_FAULT) != 0U) {
				data->regs[TAS6584_REG_CHANNEL_FAULT] = 0U;
				data->regs[TAS6584_REG_GLOB_FAULT1] = 0U;
				data->regs[TAS6584_REG_GLOB_FAULT2] = 0U;
				data->regs[TAS6584_REG_WARN] = 0U;
				v &= (uint8_t)~TAS6584_MISC3_CLEAR_FAULT;
			}
			data->regs[r] = v;
			if (r == TAS6584_REG_CH_STATE_CTRL) {
				data->regs[TAS6584_REG_CHANNEL_STATE] = v;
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
	data->regs[TAS6584_REG_CHANNEL_FAULT] = 0U;
	data->regs[TAS6584_REG_GLOB_FAULT1] = 0U;
	data->regs[TAS6584_REG_GLOB_FAULT2] = 0U;
	data->regs[TAS6584_REG_WARN] = 0U;

	if ((fault_mask & TAS6584_FAULT_OVERCURRENT) != 0U) {
		data->regs[TAS6584_REG_CHANNEL_FAULT] |= BIT(7);
	}
	if ((fault_mask & TAS6584_FAULT_DC_DETECT) != 0U) {
		data->regs[TAS6584_REG_CHANNEL_FAULT] |= BIT(3);
	}
	if ((fault_mask & TAS6584_FAULT_CLOCK) != 0U) {
		data->regs[TAS6584_REG_GLOB_FAULT1] |= TAS6584_GFAULT1_CLOCK;
	}
	if ((fault_mask & TAS6584_FAULT_PVDD_UV) != 0U) {
		data->regs[TAS6584_REG_GLOB_FAULT1] |= TAS6584_GFAULT1_PVDD_UV;
	}
	if ((fault_mask & TAS6584_FAULT_PVDD_OV) != 0U) {
		data->regs[TAS6584_REG_GLOB_FAULT1] |= TAS6584_GFAULT1_PVDD_OV;
	}
	if ((fault_mask & TAS6584_FAULT_OVERTEMP) != 0U) {
		data->regs[TAS6584_REG_GLOB_FAULT2] |= TAS6584_GFAULT2_OTSD;
	}
	if ((fault_mask & TAS6584_WARN_CLIP_OTW) != 0U) {
		data->regs[TAS6584_REG_WARN] |= BIT(4);
	}
	return 0;
}

static const struct i2c_emul_api tas6584_emul_api = {
	.transfer = tas6584_emul_transfer,
};

static int emul_tas6584_init(const struct emul *target, const struct device *parent)
{
	struct tas6584_emul_data *data = target->data;

	ARG_UNUSED(parent);
	data->cur_reg = 0U;
	tas6584_emul_reset(data);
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
