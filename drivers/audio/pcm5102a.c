/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT ti_pcm5102a

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/pcm5102a.h>

LOG_MODULE_REGISTER(pcm5102a, CONFIG_LOG_DEFAULT_LEVEL);

struct pcm5102a_config {
	struct gpio_dt_spec xsmt_gpio;
};

int pcm5102a_set_mute(const struct device *dev, bool muted)
{
	const struct pcm5102a_config *cfg = dev->config;

	if (cfg->xsmt_gpio.port == NULL || !gpio_is_ready_dt(&cfg->xsmt_gpio)) {
		return 0;
	}

	/* Guard shared /HW_MUTE wire on RT1176 where pin may be input-only */
	int ret = gpio_pin_set_dt(&cfg->xsmt_gpio, muted ? 1 : 0);
	if (ret < 0) {
		LOG_DBG("PCM5102A XSMT drive skipped (shared/input pin): %d", ret);
		return 0;
	}

	return 0;
}

static int pcm5102a_init(const struct device *dev)
{
	const struct pcm5102a_config *cfg = dev->config;

	if (cfg->xsmt_gpio.port != NULL && gpio_is_ready_dt(&cfg->xsmt_gpio)) {
		/* Attempt safe muted default only when pin supports output */
		int ret = gpio_pin_configure_dt(&cfg->xsmt_gpio, GPIO_OUTPUT_ACTIVE);
		if (ret < 0) {
			LOG_WRN("PCM5102A XSMT GPIO not configured as output (shared /HW_MUTE?): %d", ret);
		}
	}

	LOG_INF("PCM5102A-Q1 DAC control ready");
	return 0;
}

#define PCM5102A_INIT(inst)                                                      \
	static const struct pcm5102a_config pcm5102a_cfg_##inst = {              \
		.xsmt_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, xsmt_gpios, {0}),    \
	};                                                                       \
	DEVICE_DT_INST_DEFINE(inst, pcm5102a_init, NULL, NULL,                   \
			      &pcm5102a_cfg_##inst, POST_KERNEL,                 \
			      CONFIG_KERNEL_INIT_PRIORITY_DEVICE, NULL);

DT_INST_FOREACH_STATUS_OKAY(PCM5102A_INIT)
