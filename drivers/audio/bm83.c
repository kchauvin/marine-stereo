/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT microchip_bm83

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <marine_stereo/drivers/bm83.h>

LOG_MODULE_REGISTER(bm83, CONFIG_LOG_DEFAULT_LEVEL);

#define BM83_RX_LINE_MAX  192U

struct bm83_config {
	const struct device *uart;
	struct gpio_dt_spec reset_gpio;
	struct gpio_dt_spec mfb_gpio;
	struct gpio_dt_spec status_gpio;
};

struct bm83_data {
	struct k_mutex lock;
	struct bm83_state state;
	bm83_state_cb_t cb;
	void *user_data;
	char rx_buf[BM83_RX_LINE_MAX];
	size_t rx_len;
#ifndef CONFIG_UART_INTERRUPT_DRIVEN
	struct k_work_delayable rx_work;
	const struct device *self;
#endif
};

static void bm83_copy_field(char *dst, size_t dst_sz, const char *src, size_t len)
{
	size_t n = (len < dst_sz - 1U) ? len : (dst_sz - 1U);

	memcpy(dst, src, n);
	dst[n] = '\0';
}

static void bm83_notify(const struct device *dev)
{
	struct bm83_data *data = dev->data;
	bm83_state_cb_t cb;
	void *ud;
	struct bm83_state snap;

	k_mutex_lock(&data->lock, K_FOREVER);
	cb = data->cb;
	ud = data->user_data;
	snap = data->state;
	k_mutex_unlock(&data->lock);

	if (cb != NULL) {
		cb(dev, &snap, ud);
	}
}

static void bm83_handle_line(const struct device *dev, const char *line)
{
	struct bm83_data *data = dev->data;

	/* META:<title>|<artist>|<album>|<status>|<dur>|<pos> */
	if (strncmp(line, "META:", 5) == 0) {
		const char *p = line + 5;
		const char *fields[6] = {0};
		size_t flens[6] = {0};
		int f = 0;

		while (f < 6) {
			const char *sep = strchr(p, '|');

			fields[f] = p;
			if (sep == NULL) {
				flens[f] = strlen(p);
				f++;
				break;
			}
			flens[f] = (size_t)(sep - p);
			p = sep + 1;
			f++;
		}

		if (f >= 4) {
			k_mutex_lock(&data->lock, K_FOREVER);
			data->state.connected = true;
			bm83_copy_field(data->state.title, sizeof(data->state.title), fields[0], flens[0]);
			bm83_copy_field(data->state.artist, sizeof(data->state.artist), fields[1], flens[1]);
			bm83_copy_field(data->state.album, sizeof(data->state.album), fields[2], flens[2]);
			data->state.play_status = (enum bm83_play_status)strtoul(fields[3], NULL, 10);
			if (f >= 5) {
				data->state.duration_s = (uint32_t)strtoul(fields[4], NULL, 10);
			}
			if (f >= 6) {
				data->state.position_s = (uint32_t)strtoul(fields[5], NULL, 10);
			}
			k_mutex_unlock(&data->lock);
			bm83_notify(dev);
		}
	} else if (strncmp(line, "STATE:", 6) == 0) {
		/* STATE:<connected 0|1>|<status> */
		const char *p = line + 6;
		const char *sep = strchr(p, '|');

		k_mutex_lock(&data->lock, K_FOREVER);
		data->state.connected = (strtoul(p, NULL, 10) != 0U);
		if (sep != NULL) {
			data->state.play_status = (enum bm83_play_status)strtoul(sep + 1, NULL, 10);
		}
		k_mutex_unlock(&data->lock);
		bm83_notify(dev);
	}
}

static void bm83_rx_byte(const struct device *dev, uint8_t c)
{
	struct bm83_data *data = dev->data;

	if (c == '\r') {
		return;
	}
	if (c == '\n') {
		if (data->rx_len > 0U) {
			data->rx_buf[data->rx_len] = '\0';
			bm83_handle_line(dev, data->rx_buf);
			data->rx_len = 0U;
		}
	} else if (data->rx_len < (sizeof(data->rx_buf) - 1U)) {
		data->rx_buf[data->rx_len++] = (char)c;
	}
}

#ifdef CONFIG_UART_INTERRUPT_DRIVEN
static void bm83_uart_isr(const struct device *uart, void *user_data)
{
	const struct device *dev = user_data;
	uint8_t c;

	while (uart_irq_update(uart) && uart_irq_rx_ready(uart)) {
		while (uart_fifo_read(uart, &c, 1) == 1) {
			bm83_rx_byte(dev, c);
		}
	}
}
#else
static void bm83_poll_work_handler(struct k_work *work)
{
	struct k_work_delayable *dwork = k_work_delayable_from_work(work);
	struct bm83_data *data = CONTAINER_OF(dwork, struct bm83_data, rx_work);
	const struct device *dev = data->self;
	const struct bm83_config *cfg = dev->config;
	uint8_t c;

	if (cfg->uart != NULL && device_is_ready(cfg->uart)) {
		while (uart_poll_in(cfg->uart, &c) == 0) {
			bm83_rx_byte(dev, c);
		}
	}
	(void)k_work_schedule(&data->rx_work, K_MSEC(20));
}
#endif

static void bm83_uart_send_str(const struct device *uart, const char *s)
{
	if (uart == NULL || !device_is_ready(uart)) {
		return;
	}
	while (*s != '\0') {
		uart_poll_out(uart, (unsigned char)*s++);
	}
}

int bm83_send_media_cmd(const struct device *dev, enum bm83_media_cmd cmd)
{
	const struct bm83_config *cfg = dev->config;
	struct bm83_data *data = dev->data;
	const char *wire;

	switch (cmd) {
	case BM83_CMD_PLAY:
		wire = "CMD:PLAY\n";
		break;
	case BM83_CMD_PAUSE:
		wire = "CMD:PAUSE\n";
		break;
	case BM83_CMD_NEXT:
		wire = "CMD:NEXT\n";
		break;
	case BM83_CMD_PREV:
		wire = "CMD:PREV\n";
		break;
	default:
		return -EINVAL;
	}

	bm83_uart_send_str(cfg->uart, wire);

	/* Optimistically reflect play/pause locally when no PTY simulator is attached */
	k_mutex_lock(&data->lock, K_FOREVER);
	if (cmd == BM83_CMD_PLAY) {
		data->state.play_status = BM83_PLAY_PLAYING;
	} else if (cmd == BM83_CMD_PAUSE) {
		data->state.play_status = BM83_PLAY_PAUSED;
	}
	k_mutex_unlock(&data->lock);
	bm83_notify(dev);
	return 0;
}

int bm83_get_state(const struct device *dev, struct bm83_state *st)
{
	struct bm83_data *data = dev->data;

	if (st == NULL) {
		return -EINVAL;
	}

	k_mutex_lock(&data->lock, K_FOREVER);
	*st = data->state;
	k_mutex_unlock(&data->lock);
	return 0;
}

int bm83_register_cb(const struct device *dev, bm83_state_cb_t cb, void *user_data)
{
	struct bm83_data *data = dev->data;

	k_mutex_lock(&data->lock, K_FOREVER);
	data->cb = cb;
	data->user_data = user_data;
	k_mutex_unlock(&data->lock);
	return 0;
}

int bm83_sim_inject_state(const struct device *dev, const struct bm83_state *st)
{
	struct bm83_data *data = dev->data;

	if (st == NULL) {
		return -EINVAL;
	}

	k_mutex_lock(&data->lock, K_FOREVER);
	data->state = *st;
	data->state.title[sizeof(data->state.title) - 1U] = '\0';
	data->state.artist[sizeof(data->state.artist) - 1U] = '\0';
	data->state.album[sizeof(data->state.album) - 1U] = '\0';
	k_mutex_unlock(&data->lock);

	bm83_notify(dev);
	return 0;
}

static int bm83_init(const struct device *dev)
{
	const struct bm83_config *cfg = dev->config;
	struct bm83_data *data = dev->data;

	k_mutex_init(&data->lock);
	data->state.connected = false;
	data->state.play_status = BM83_PLAY_STOPPED;
	strcpy(data->state.title, "No Bluetooth Device");
	strcpy(data->state.artist, "-");
	strcpy(data->state.album, "-");

	if (cfg->reset_gpio.port != NULL && gpio_is_ready_dt(&cfg->reset_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->reset_gpio, GPIO_OUTPUT_INACTIVE);
	}
	if (cfg->mfb_gpio.port != NULL && gpio_is_ready_dt(&cfg->mfb_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->mfb_gpio, GPIO_OUTPUT_INACTIVE);
	}
	if (cfg->status_gpio.port != NULL && gpio_is_ready_dt(&cfg->status_gpio)) {
		(void)gpio_pin_configure_dt(&cfg->status_gpio, GPIO_INPUT);
	}

#ifdef CONFIG_UART_INTERRUPT_DRIVEN
	if (cfg->uart != NULL && device_is_ready(cfg->uart)) {
		uart_irq_callback_user_data_set(cfg->uart, bm83_uart_isr, (void *)dev);
		uart_irq_rx_enable(cfg->uart);
	}
#else
	data->self = dev;
	k_work_init_delayable(&data->rx_work, bm83_poll_work_handler);
	if (cfg->uart != NULL && device_is_ready(cfg->uart)) {
		(void)k_work_schedule(&data->rx_work, K_MSEC(50));
	}
#endif

	LOG_INF("BM83 Bluetooth audio driver ready on UART %s",
		(cfg->uart != NULL) ? cfg->uart->name : "<none>");
	return 0;
}

#define BM83_INIT(inst)                                                           \
	static struct bm83_data bm83_data_##inst;                                 \
	static const struct bm83_config bm83_cfg_##inst = {                       \
		.uart = DEVICE_DT_GET(DT_INST_BUS(inst)),                         \
		.reset_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, reset_gpios, {0}),   \
		.mfb_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, mfb_gpios, {0}),       \
		.status_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, status_gpios, {0}), \
	};                                                                        \
	DEVICE_DT_INST_DEFINE(inst, bm83_init, NULL, &bm83_data_##inst,           \
			      &bm83_cfg_##inst, POST_KERNEL,                      \
			      CONFIG_APPLICATION_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(BM83_INIT)
