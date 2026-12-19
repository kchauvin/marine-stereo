/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/drivers/gpio.h>
#if defined(CONFIG_ADC_EMUL)
#include <zephyr/drivers/adc/adc_emul.h>
#endif
#if defined(CONFIG_GPIO_EMUL)
#include <zephyr/drivers/gpio/gpio_emul.h>
#endif
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/tas6584.h>
#include <marine_stereo/stereo_core.h>

LOG_MODULE_REGISTER(hw_monitor, CONFIG_LOG_DEFAULT_LEVEL);

static const struct gpio_dt_spec gpio_pwr_fail =
	GPIO_DT_SPEC_GET(DT_NODELABEL(pwr_fail_irq), gpios);
static const struct gpio_dt_spec gpio_rem_fault =
	GPIO_DT_SPEC_GET(DT_NODELABEL(rem_fault_irq), gpios);
static const struct device *const dev_amp = DEVICE_DT_GET(DT_NODELABEL(tas6584));

static const struct adc_dt_spec adc_vbat =
	ADC_DT_SPEC_GET_BY_NAME(DT_PATH(zephyr_user), vbat_mon);
static const struct adc_dt_spec adc_ant =
	ADC_DT_SPEC_GET_BY_NAME(DT_PATH(zephyr_user), ant_isense);
static const struct adc_dt_spec adc_temp =
	ADC_DT_SPEC_GET_BY_NAME(DT_PATH(zephyr_user), amp_temp);

/* 10k B=3435 NTC with 10k pull-up to 1800 mV (voltage_mv -> tenths deg C) */
static const struct {
	int32_t mv;
	int16_t temp_dc;
} ntc_lut[] = {
	{ 162,  1000 },
	{ 227,  850  },
	{ 325,  700  },
	{ 469,  550  },
	{ 662,  400  },
	{ 900,  250  },
	{ 1152, 100  },
	{ 1385, -50  },
	{ 1564, -200 },
};

static int16_t ntc_mv_to_temp_dc(int32_t mv)
{
	if (mv <= ntc_lut[0].mv) {
		return ntc_lut[0].temp_dc;
	}
	for (size_t i = 1; i < ARRAY_SIZE(ntc_lut); i++) {
		if (mv <= ntc_lut[i].mv) {
			int32_t dm = ntc_lut[i].mv - ntc_lut[i - 1].mv;
			int32_t dt = ntc_lut[i].temp_dc - ntc_lut[i - 1].temp_dc;

			return (int16_t)(ntc_lut[i - 1].temp_dc + ((mv - ntc_lut[i - 1].mv) * dt) / dm);
		}
	}
	return ntc_lut[ARRAY_SIZE(ntc_lut) - 1].temp_dc;
}

static int read_adc_mv(const struct adc_dt_spec *spec, int32_t *out_mv)
{
	int16_t raw = 0;
	struct adc_sequence seq = {
		.buffer = &raw,
		.buffer_size = sizeof(raw),
	};
	int ret;

	if (!adc_is_ready_dt(spec)) {
		return -ENODEV;
	}
	ret = adc_sequence_init_dt(spec, &seq);
	if (ret < 0) {
		return ret;
	}
	ret = adc_read_dt(spec, &seq);
	if (ret < 0) {
		return ret;
	}

	int32_t val_mv = raw;

	ret = adc_raw_to_millivolts_dt(spec, &val_mv);
	if (ret < 0) {
		/* Fallback: assume 12-bit 1800 mV or raw mV */
		val_mv = (raw < 0) ? 0 : raw;
	}
	*out_mv = (val_mv < 0) ? 0 : val_mv;
	return 0;
}

void hw_monitor_poll(void)
{
	int32_t vbat_adc_mv = 0;
	int32_t ant_adc_mv = 0;
	int32_t temp_adc_mv = 0;
	uint8_t fault_mask = 0U;

	if (gpio_is_ready_dt(&gpio_pwr_fail)) {
		int pfail = gpio_pin_get_dt(&gpio_pwr_fail);

		if (pfail >= 0) {
			(void)stereo_core_set_hw_mute(pfail != 0);
		}
	}

	if (gpio_is_ready_dt(&gpio_rem_fault)) {
		int rfault = gpio_pin_get_dt(&gpio_rem_fault);

		if (rfault >= 0) {
			stereo_core_set_rem_fault(rfault != 0);
		}
	}

	if (device_is_ready(dev_amp) && tas6584_get_fault_status(dev_amp, &fault_mask) == 0) {
		(void)stereo_core_set_amp_fault(fault_mask);
	}

	if (read_adc_mv(&adc_vbat, &vbat_adc_mv) == 0 &&
	    read_adc_mv(&adc_ant, &ant_adc_mv) == 0 &&
	    read_adc_mv(&adc_temp, &temp_adc_mv) == 0) {
		/* VBAT divider: 240k / 10k = 25:1 */
		uint32_t vbat_mv = (uint32_t)vbat_adc_mv * 25U;
		/* TPS7B7702 SENSE2 2:1 divider: 1650 mV ~ 300 mA */
		uint32_t ant_ma = ((uint32_t)ant_adc_mv * 300U) / 1650U;
		int16_t temp_dc = ntc_mv_to_temp_dc(temp_adc_mv);

		stereo_core_set_telemetry(vbat_mv, ant_ma, temp_dc);
	}
}

int hw_monitor_init(void)
{
	if (gpio_is_ready_dt(&gpio_pwr_fail)) {
		(void)gpio_pin_configure_dt(&gpio_pwr_fail, GPIO_INPUT);
	}
	if (gpio_is_ready_dt(&gpio_rem_fault)) {
		(void)gpio_pin_configure_dt(&gpio_rem_fault, GPIO_INPUT);
	}
	if (adc_is_ready_dt(&adc_vbat)) {
		(void)adc_channel_setup_dt(&adc_vbat);
	}
	if (adc_is_ready_dt(&adc_ant)) {
		(void)adc_channel_setup_dt(&adc_ant);
	}
	if (adc_is_ready_dt(&adc_temp)) {
		(void)adc_channel_setup_dt(&adc_temp);
	}

#if defined(CONFIG_GPIO_EMUL)
	if (gpio_is_ready_dt(&gpio_pwr_fail)) {
		(void)gpio_emul_input_set(gpio_pwr_fail.port, gpio_pwr_fail.pin, 1);
	}
	if (gpio_is_ready_dt(&gpio_rem_fault)) {
		(void)gpio_emul_input_set(gpio_rem_fault.port, gpio_rem_fault.pin, 1);
	}
#endif
#if defined(CONFIG_ADC_EMUL)
	if (adc_is_ready_dt(&adc_vbat)) {
		(void)adc_emul_const_value_set(adc_vbat.dev, adc_vbat.channel_id, 540U);
	}
	if (adc_is_ready_dt(&adc_ant)) {
		(void)adc_emul_const_value_set(adc_ant.dev, adc_ant.channel_id, 330U);
	}
	if (adc_is_ready_dt(&adc_temp)) {
		(void)adc_emul_const_value_set(adc_temp.dev, adc_temp.channel_id, 900U);
	}
#endif

	LOG_INF("hw_monitor initialized (GPIO fault + 3-ch LPADC telemetry)");
	return 0;
}
