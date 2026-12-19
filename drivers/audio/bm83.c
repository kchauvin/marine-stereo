/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Microchip BM83SM1-00AA (IS2083) Host-Mode binary UART protocol driver.
 * Packet framing: [0xAA, len_hi, len_lo, opcode, params..., checksum]
 *   checksum = (0x100 - (sum(len_hi .. last_param) & 0xFF)) & 0xFF
 *
 * Verified against Microchip BM83 Host Mode / IS2083 Turnkey documentation:
 *   - 0x02 MMI_Action (play/pause/next/prev)
 *   - 0x0B AVC_Vendor_Dependent_Cmd (AVRCP PDU 0x30 GetPlayStatus, 0x20 GetElementAttributes)
 *   - 0x00 Command_ACK event
 *   - 0x01 BTM_Status_Event
 *   - 0x1A AVC_Vendor_Dependent_Event (AVRCP metadata & playback status)
 *
 * NOTE: Factory BM83SM1-00AA ships in Embedded mode (UART disabled) and must be
 * flashed with Host Mode IS2083 Turnkey firmware via isUpdate before deployment.
 */

#define DT_DRV_COMPAT microchip_bm83

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/byteorder.h>
#include <marine_stereo/drivers/bm83.h>

LOG_MODULE_REGISTER(bm83, CONFIG_LOG_DEFAULT_LEVEL);

#define BM83_SYNC_BYTE              0xAAU
#define BM83_RX_MAX_PAYLOAD         256U

/* Host -> BM83 opcodes */
#define BM83_CMD_MMI_ACTION         0x02U
#define BM83_CMD_AVC_VENDOR         0x0BU

/* MMI_Action codes */
#define BM83_MMI_PLAY               0x32U
#define BM83_MMI_PAUSE              0x33U
#define BM83_MMI_NEXT               0x34U
#define BM83_MMI_PREV               0x35U

/* AVRCP PDU IDs (inside AVC_Vendor_Dependent_Cmd / Event) */
#define BM83_AVRCP_GET_ELEM_ATTRS   0x20U
#define BM83_AVRCP_GET_PLAY_STATUS  0x30U

/* AVRCP Element Attribute IDs */
#define BM83_ATTR_TITLE             0x01U
#define BM83_ATTR_ARTIST            0x02U
#define BM83_ATTR_ALBUM             0x03U

/* BM83 -> Host event opcodes */
#define BM83_EVT_CMD_ACK            0x00U
#define BM83_EVT_BTM_STATUS         0x01U
#define BM83_EVT_AVC_VENDOR         0x1AU

enum bm83_rx_state {
	RX_SYNC = 0,
	RX_LEN_HI,
	RX_LEN_LO,
	RX_PAYLOAD,
	RX_CHECKSUM,
};

struct bm83_config {
	const struct device *uart;
	struct gpio_dt_spec reset_gpio;
	struct gpio_dt_spec mfb_gpio;
	struct gpio_dt_spec status_gpio;
	uint8_t device_index;
	uint16_t rx_poll_ms;
	uint16_t rx_init_delay_ms;
};

struct bm83_data {
	struct k_mutex lock;
	struct bm83_state state;
	bm83_state_cb_t cb;
	void *user_data;
	enum bm83_rx_state rx_state;
	uint16_t rx_expected;
	uint16_t rx_pos;
	uint8_t rx_sum;
	uint8_t rx_buf[BM83_RX_MAX_PAYLOAD];
#ifndef CONFIG_UART_INTERRUPT_DRIVEN
	struct k_work_delayable rx_work;
	const struct device *self;
#endif
};

static uint8_t bm83_checksum(uint16_t len, const uint8_t *payload)
{
	uint32_t sum = (uint8_t)(len >> 8) + (uint8_t)(len & 0xFFU);

	for (uint16_t i = 0; i < len; i++) {
		sum += payload[i];
	}
	return (uint8_t)(0x100U - (sum & 0xFFU));
}

static void bm83_copy_field(char *dst, size_t dst_sz, const uint8_t *src, size_t len)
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

static void bm83_handle_avrcp_event(const struct device *dev, const uint8_t *p, uint16_t len)
{
	struct bm83_data *data = dev->data;

	/* Payload after opcode: [dev_idx, pdu_id, ...] */
	if (len < 2U) {
		return;
	}
	uint8_t pdu_id = p[1];

	if (pdu_id == BM83_AVRCP_GET_PLAY_STATUS && len >= 11U) {
		uint32_t song_len_ms = sys_get_be32(&p[2]);
		uint32_t song_pos_ms = sys_get_be32(&p[6]);
		uint8_t play_st = p[10];

		k_mutex_lock(&data->lock, K_FOREVER);
		data->state.connected = true;
		data->state.duration_s = song_len_ms / 1000U;
		data->state.position_s = song_pos_ms / 1000U;
		if (play_st == 0x01U) {
			data->state.play_status = BM83_PLAY_PLAYING;
		} else if (play_st == 0x02U) {
			data->state.play_status = BM83_PLAY_PAUSED;
		} else {
			data->state.play_status = BM83_PLAY_STOPPED;
		}
		k_mutex_unlock(&data->lock);
		bm83_notify(dev);
	} else if (pdu_id == BM83_AVRCP_GET_ELEM_ATTRS && len >= 3U) {
		uint8_t num_attrs = p[2];
		uint16_t off = 3U;

		k_mutex_lock(&data->lock, K_FOREVER);
		data->state.connected = true;
		for (uint8_t i = 0; i < num_attrs && (off + 8U) <= len; i++) {
			uint32_t attr_id = sys_get_be32(&p[off]);
			/* p[off+4..off+5] = charset ID (0x006A UTF-8) */
			uint16_t slen = sys_get_be16(&p[off + 6U]);

			off += 8U;
			if ((uint32_t)off + slen > len) {
				break;
			}
			if (attr_id == BM83_ATTR_TITLE) {
				bm83_copy_field(data->state.title, sizeof(data->state.title),
						&p[off], slen);
			} else if (attr_id == BM83_ATTR_ARTIST) {
				bm83_copy_field(data->state.artist, sizeof(data->state.artist),
						&p[off], slen);
			} else if (attr_id == BM83_ATTR_ALBUM) {
				bm83_copy_field(data->state.album, sizeof(data->state.album),
						&p[off], slen);
			}
			off += slen;
		}
		k_mutex_unlock(&data->lock);
		bm83_notify(dev);
	}
}

static void bm83_handle_packet(const struct device *dev, const uint8_t *payload, uint16_t len)
{
	struct bm83_data *data = dev->data;

	if (len < 1U) {
		return;
	}
	uint8_t evt = payload[0];

	switch (evt) {
	case BM83_EVT_CMD_ACK:
		if (len >= 3U && payload[2] != 0x00U) {
			LOG_WRN("BM83 ACK error for cmd 0x%02x: status=0x%02x",
				payload[1], payload[2]);
		}
		break;
	case BM83_EVT_BTM_STATUS:
		if (len >= 2U) {
			k_mutex_lock(&data->lock, K_FOREVER);
			data->state.connected = (payload[1] != 0x00U);
			k_mutex_unlock(&data->lock);
			bm83_notify(dev);
		}
		break;
	case BM83_EVT_AVC_VENDOR:
		bm83_handle_avrcp_event(dev, payload + 1U, len - 1U);
		break;
	default:
		LOG_DBG("BM83 unhandled event 0x%02x (len=%u)", evt, len);
		break;
	}
}

static void bm83_rx_byte(const struct device *dev, uint8_t c)
{
	struct bm83_data *data = dev->data;

	switch (data->rx_state) {
	case RX_SYNC:
		if (c == BM83_SYNC_BYTE) {
			data->rx_state = RX_LEN_HI;
		}
		break;
	case RX_LEN_HI:
		data->rx_expected = (uint16_t)c << 8;
		data->rx_sum = c;
		data->rx_state = RX_LEN_LO;
		break;
	case RX_LEN_LO:
		data->rx_expected |= c;
		data->rx_sum = (uint8_t)(data->rx_sum + c);
		data->rx_pos = 0U;
		if (data->rx_expected == 0U || data->rx_expected > BM83_RX_MAX_PAYLOAD) {
			data->rx_state = RX_SYNC;
		} else {
			data->rx_state = RX_PAYLOAD;
		}
		break;
	case RX_PAYLOAD:
		data->rx_buf[data->rx_pos++] = c;
		data->rx_sum = (uint8_t)(data->rx_sum + c);
		if (data->rx_pos >= data->rx_expected) {
			data->rx_state = RX_CHECKSUM;
		}
		break;
	case RX_CHECKSUM: {
		uint8_t expected_chk = (uint8_t)(0x100U - data->rx_sum);

		if (c == expected_chk) {
			bm83_handle_packet(dev, data->rx_buf, data->rx_expected);
		} else {
			LOG_WRN("BM83 RX checksum mismatch (got 0x%02x expected 0x%02x)",
				c, expected_chk);
		}
		data->rx_state = RX_SYNC;
		break;
	}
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
	(void)k_work_schedule(&data->rx_work, K_MSEC(cfg->rx_poll_ms));
}
#endif

static void bm83_send_packet(const struct device *uart, const uint8_t *payload, uint16_t len)
{
	if (uart == NULL || !device_is_ready(uart)) {
		return;
	}
	uint8_t chk = bm83_checksum(len, payload);

	uart_poll_out(uart, BM83_SYNC_BYTE);
	uart_poll_out(uart, (uint8_t)(len >> 8));
	uart_poll_out(uart, (uint8_t)(len & 0xFFU));
	for (uint16_t i = 0; i < len; i++) {
		uart_poll_out(uart, payload[i]);
	}
	uart_poll_out(uart, chk);
}

int bm83_send_media_cmd(const struct device *dev, enum bm83_media_cmd cmd)
{
	const struct bm83_config *cfg = dev->config;
	struct bm83_data *data = dev->data;
	uint8_t mmi_action;

	switch (cmd) {
	case BM83_CMD_PLAY:
		mmi_action = BM83_MMI_PLAY;
		break;
	case BM83_CMD_PAUSE:
		mmi_action = BM83_MMI_PAUSE;
		break;
	case BM83_CMD_NEXT:
		mmi_action = BM83_MMI_NEXT;
		break;
	case BM83_CMD_PREV:
		mmi_action = BM83_MMI_PREV;
		break;
	default:
		return -EINVAL;
	}

	uint8_t mmi_pkt[3] = { BM83_CMD_MMI_ACTION, cfg->device_index, mmi_action };

	bm83_send_packet(cfg->uart, mmi_pkt, sizeof(mmi_pkt));

	/* Request updated play status & track metadata via AVRCP vendor-dependent cmds */
	uint8_t status_pkt[3] = { BM83_CMD_AVC_VENDOR, cfg->device_index, BM83_AVRCP_GET_PLAY_STATUS };
	uint8_t attrs_pkt[3] = { BM83_CMD_AVC_VENDOR, cfg->device_index, BM83_AVRCP_GET_ELEM_ATTRS };

	bm83_send_packet(cfg->uart, status_pkt, sizeof(status_pkt));
	bm83_send_packet(cfg->uart, attrs_pkt, sizeof(attrs_pkt));

	/* Optimistically reflect play/pause locally when no host-mode peer is attached */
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
	data->rx_state = RX_SYNC;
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
		(void)k_work_schedule(&data->rx_work, K_MSEC(cfg->rx_init_delay_ms));
	}
#endif

	LOG_INF("BM83 Bluetooth audio driver ready on UART %s (IS2083 0xAA, dev_idx=%u poll=%ums)",
		(cfg->uart != NULL) ? cfg->uart->name : "<none>",
		cfg->device_index, cfg->rx_poll_ms);
	return 0;
}

#define BM83_INIT(inst)                                                           \
	static struct bm83_data bm83_data_##inst;                                 \
	static const struct bm83_config bm83_cfg_##inst = {                       \
		.uart = DEVICE_DT_GET(DT_INST_BUS(inst)),                         \
		.reset_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, reset_gpios, {0}),   \
		.mfb_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, mfb_gpios, {0}),       \
		.status_gpio = GPIO_DT_SPEC_INST_GET_OR(inst, status_gpios, {0}), \
		.device_index = DT_INST_PROP(inst, device_index),                 \
		.rx_poll_ms = DT_INST_PROP(inst, rx_poll_ms),                     \
		.rx_init_delay_ms = DT_INST_PROP(inst, rx_init_delay_ms),         \
	};                                                                        \
	DEVICE_DT_INST_DEFINE(inst, bm83_init, NULL, &bm83_data_##inst,           \
			      &bm83_cfg_##inst, POST_KERNEL,                      \
			      CONFIG_APPLICATION_INIT_PRIORITY, NULL);

DT_INST_FOREACH_STATUS_OKAY(BM83_INIT)
