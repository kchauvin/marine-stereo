/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <zephyr/device.h>
#include <zephyr/drivers/can.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/n2k/fusion_link.h>
#include <marine_stereo/n2k/n2k_can.h>
#include <marine_stereo/stereo_core.h>

LOG_MODULE_REGISTER(main, CONFIG_LOG_DEFAULT_LEVEL);

extern int hw_monitor_init(void);
extern void hw_monitor_poll(void);

static const struct device *const can_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));
static const struct gpio_dt_spec status_led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);

static struct n2k_ctx g_n2k_ctx;
CAN_MSGQ_DEFINE(n2k_rx_msgq, 128);
static K_SEM_DEFINE(app_ready_sem, 0, 1);

struct n2k_ctx *app_get_n2k_ctx(void)
{
	return device_is_ready(can_dev) ? &g_n2k_ctx : NULL;
}

static void on_n2k_pgn(const struct n2k_header *hdr, const uint8_t *data,
		       uint8_t len, void *user_data)
{
	ARG_UNUSED(user_data);

	if (hdr->pgn == N2K_PGN_FUSION_CMD &&
	    (hdr->dst == N2K_ADDR_BROADCAST || hdr->dst == g_n2k_ctx.src_addr)) {
		struct fusion_cmd cmd;
		bool bcast = false;

		if (fusion_link_handle_pgn126720(data, len, &cmd) == 0) {
			LOG_INF("RX Fusion-Link cmd prop_id=%u from SA=%u", cmd.prop_id, hdr->src);
			(void)stereo_core_handle_fusion_cmd(&cmd, &bcast);
			if (bcast) {
				(void)stereo_core_broadcast_status();
			}
		}
	}
}

static void n2k_thread_fn(void *p1, void *p2, void *p3)
{
	struct can_frame frame;
	int64_t next_status_ms;

	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	k_sem_take(&app_ready_sem, K_FOREVER);
	next_status_ms = k_uptime_get() + 2000;

	while (true) {
		if (k_msgq_get(&n2k_rx_msgq, &frame, K_MSEC(200)) == 0) {
			(void)n2k_rx_process_frame(&g_n2k_ctx, &frame);
		}
		hw_monitor_poll();

		if (k_uptime_get() >= next_status_ms) {
			(void)stereo_core_broadcast_status();
			next_status_ms = k_uptime_get() + 5000;
		}
	}
}

K_THREAD_DEFINE(n2k_tid, 4096, n2k_thread_fn, NULL, NULL, NULL, 7, 0, 0);

int main(void)
{
	struct can_filter ext_filter = {
		.flags = CAN_FILTER_IDE,
		.id = 0U,
		.mask = 0U,
	};
	int ret;

	LOG_INF("Open Marine Stereo V1 starting (board=%s)", CONFIG_BOARD);

	(void)stereo_core_init();
	(void)hw_monitor_init();

	if (gpio_is_ready_dt(&status_led)) {
		(void)gpio_pin_configure_dt(&status_led, GPIO_OUTPUT_INACTIVE);
	}

	if (device_is_ready(can_dev)) {
#if DT_NODE_HAS_COMPAT(DT_CHOSEN(zephyr_canbus), zephyr_can_loopback)
		(void)can_set_mode(can_dev, CAN_MODE_LOOPBACK);
#endif
		(void)can_set_bitrate(can_dev, 250000);
		ret = can_start(can_dev);
		if (ret < 0 && ret != -EALREADY) {
			LOG_ERR("can_start failed: %d", ret);
		}
		ret = can_add_rx_filter_msgq(can_dev, &n2k_rx_msgq, &ext_filter);
		if (ret < 0) {
			LOG_ERR("can_add_rx_filter_msgq failed: %d", ret);
		}
		(void)n2k_init(&g_n2k_ctx, can_dev, N2K_DEFAULT_SRC_ADDR,
			       0x000123U, on_n2k_pgn, NULL);
		stereo_core_register_n2k(&g_n2k_ctx);
		(void)n2k_send_address_claim(&g_n2k_ctx);
		(void)stereo_core_broadcast_status();
		LOG_INF("NMEA 2000 active on %s (SA=%u, 250 kbps)",
			can_dev->name, g_n2k_ctx.src_addr);
	} else {
		LOG_WRN("CAN device not ready");
	}
	k_sem_give(&app_ready_sem);

	while (true) {
		if (gpio_is_ready_dt(&status_led)) {
			(void)gpio_pin_toggle_dt(&status_led);
		}
		k_sleep(K_MSEC(1000));
	}
	return 0;
}
