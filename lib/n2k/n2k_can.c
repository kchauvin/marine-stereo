/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <errno.h>
#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/byteorder.h>
#include <marine_stereo/n2k/n2k_can.h>

LOG_MODULE_REGISTER(n2k_can, CONFIG_LOG_DEFAULT_LEVEL);

#define N2K_FP_TIMEOUT_MS  1000LL

uint32_t n2k_pack_can_id(uint8_t priority, uint32_t pgn, uint8_t src, uint8_t dst)
{
	uint32_t pf = (pgn >> 8) & 0xFFU;
	uint32_t rdp = (pgn >> 16) & 0x03U;
	uint32_t id = ((uint32_t)(priority & 0x07U) << 26) | (rdp << 24) | (pf << 16) | src;

	if (pf < 240U) {
		/* PDU1: destination-specific */
		id |= ((uint32_t)dst << 8);
	} else {
		/* PDU2: broadcast, PS is PGN LSB */
		id |= ((pgn & 0xFFU) << 8);
	}
	return id;
}

void n2k_unpack_can_id(uint32_t can_id, struct n2k_header *hdr)
{
	uint32_t rdp = (can_id >> 24) & 0x03U;
	uint8_t pf = (uint8_t)((can_id >> 16) & 0xFFU);
	uint8_t ps = (uint8_t)((can_id >> 8) & 0xFFU);

	hdr->priority = (uint8_t)((can_id >> 26) & 0x07U);
	hdr->src = (uint8_t)(can_id & 0xFFU);
	if (pf < 240U) {
		hdr->dst = ps;
		hdr->pgn = (rdp << 16) | ((uint32_t)pf << 8);
	} else {
		hdr->dst = N2K_ADDR_BROADCAST;
		hdr->pgn = (rdp << 16) | ((uint32_t)pf << 8) | ps;
	}
}

uint64_t n2k_build_iso_name(uint32_t unique_num, uint16_t mfg_code,
			    uint8_t dev_func, uint8_t dev_class,
			    uint8_t industry_group, bool arbitrary_addr)
{
	uint64_t name = 0ULL;

	name |= (uint64_t)(unique_num & 0x1FFFFFU);
	name |= (uint64_t)(mfg_code & 0x7FFU) << 21;
	name |= (uint64_t)(dev_func & 0xFFU) << 40;
	name |= (uint64_t)(dev_class & 0x7FU) << 49;
	name |= (uint64_t)(industry_group & 0x07U) << 60;
	if (arbitrary_addr) {
		name |= (1ULL << 63);
	}
	return name;
}

bool n2k_is_fast_packet_pgn(uint32_t pgn)
{
	switch (pgn) {
	case N2K_PGN_FUSION_CMD:
	case N2K_PGN_PRODUCT_INFO:
	case N2K_PGN_FUSION_STATUS:
		return true;
	default:
		return false;
	}
}

int n2k_init(struct n2k_ctx *ctx, const struct device *can_dev,
	     uint8_t src_addr, uint32_t unique_num,
	     n2k_pgn_cb_t rx_cb, void *user_data)
{
	if (ctx == NULL || can_dev == NULL) {
		return -EINVAL;
	}

	memset(ctx, 0, sizeof(*ctx));
	ctx->can_dev = can_dev;
	ctx->src_addr = src_addr;
	ctx->iso_name = n2k_build_iso_name(unique_num, N2K_MFG_FUSION,
					   N2K_DEV_FUNC_AUDIO, N2K_DEV_CLASS_ENT,
					   N2K_INDUSTRY_MARINE, true);
	ctx->rx_cb = rx_cb;
	ctx->rx_user_data = user_data;
	return 0;
}

int n2k_send_single_frame(struct n2k_ctx *ctx, uint8_t priority, uint32_t pgn,
			  uint8_t dst, const uint8_t *data, uint8_t len)
{
	struct can_frame frame = {0};

	if (ctx == NULL || ctx->can_dev == NULL || len > 8U) {
		return -EINVAL;
	}

	frame.id = n2k_pack_can_id(priority, pgn, ctx->src_addr, dst);
	frame.flags = CAN_FRAME_IDE;
	frame.dlc = len;
	if (len > 0U && data != NULL) {
		memcpy(frame.data, data, len);
	}

	return can_send(ctx->can_dev, &frame, K_MSEC(50), NULL, NULL);
}

int n2k_send_fast_packet(struct n2k_ctx *ctx, uint8_t priority, uint32_t pgn,
			 uint8_t dst, const uint8_t *data, uint8_t len)
{
	uint8_t seq_idx;
	uint8_t seq;
	uint8_t offset = 0U;
	uint8_t frame_num = 0U;
	int ret;

	if (ctx == NULL || ctx->can_dev == NULL || data == NULL ||
	    len == 0U || len > N2K_MAX_FAST_PACKET_LEN) {
		return -EINVAL;
	}

	seq_idx = (uint8_t)(pgn & 0x03U);
	seq = ctx->fp_seq[seq_idx] & 0x07U;
	ctx->fp_seq[seq_idx] = (uint8_t)((seq + 1U) & 0x07U);

	while (offset < len) {
		struct can_frame frame = {0};
		uint8_t copy_n;

		frame.id = n2k_pack_can_id(priority, pgn, ctx->src_addr, dst);
		frame.flags = CAN_FRAME_IDE;
		frame.dlc = 8U;
		memset(frame.data, 0xFF, sizeof(frame.data));

		if (frame_num == 0U) {
			frame.data[0] = (uint8_t)(seq << 5);
			frame.data[1] = len;
			copy_n = (uint8_t)((len - offset < 6U) ? (len - offset) : 6U);
			memcpy(&frame.data[2], &data[offset], copy_n);
		} else {
			frame.data[0] = (uint8_t)((seq << 5) | (frame_num & 0x1FU));
			copy_n = (uint8_t)((len - offset < 7U) ? (len - offset) : 7U);
			memcpy(&frame.data[1], &data[offset], copy_n);
		}

		ret = can_send(ctx->can_dev, &frame, K_MSEC(50), NULL, NULL);
		if (ret < 0) {
			return ret;
		}
		offset = (uint8_t)(offset + copy_n);
		frame_num++;
	}

	return 0;
}

int n2k_send_address_claim(struct n2k_ctx *ctx)
{
	uint8_t payload[8];

	sys_put_le64(ctx->iso_name, payload);
	return n2k_send_single_frame(ctx, 6U, N2K_PGN_ADDRESS_CLAIM,
				     N2K_ADDR_BROADCAST, payload, sizeof(payload));
}

static void put_padded_ascii(uint8_t *dst, size_t field_len, const char *str)
{
	size_t slen = strlen(str);
	size_t n = (slen < field_len) ? slen : field_len;

	memset(dst, 0xFF, field_len);
	memcpy(dst, str, n);
}

int n2k_send_product_info(struct n2k_ctx *ctx)
{
	uint8_t buf[134];

	memset(buf, 0xFF, sizeof(buf));
	sys_put_le16(2100U, &buf[0]); /* NMEA 2000 version 2.100 */
	sys_put_le16(100U, &buf[2]);  /* Product code */
	put_padded_ascii(&buf[4], 32U, "Open Marine Stereo V1");
	put_padded_ascii(&buf[36], 32U, "0.1.0");
	put_padded_ascii(&buf[68], 32U, "Rev A");
	put_padded_ascii(&buf[100], 32U, "OMS-V1-0001");
	buf[132] = 0U; /* Certification level */
	buf[133] = 1U; /* Load equivalency (1 LEN) */

	return n2k_send_fast_packet(ctx, 6U, N2K_PGN_PRODUCT_INFO,
				    N2K_ADDR_BROADCAST, buf, sizeof(buf));
}

static void n2k_handle_complete_pgn(struct n2k_ctx *ctx, const struct n2k_header *hdr,
				    const uint8_t *data, uint8_t len)
{
	if (hdr->pgn == N2K_PGN_ISO_REQUEST && len >= 3U &&
	    (hdr->dst == N2K_ADDR_BROADCAST || hdr->dst == ctx->src_addr)) {
		uint32_t req_pgn = (uint32_t)data[0] | ((uint32_t)data[1] << 8) |
				   ((uint32_t)data[2] << 16);

		if (req_pgn == N2K_PGN_ADDRESS_CLAIM) {
			(void)n2k_send_address_claim(ctx);
		} else if (req_pgn == N2K_PGN_PRODUCT_INFO) {
			(void)n2k_send_product_info(ctx);
		}
	}

	if (ctx->rx_cb != NULL) {
		ctx->rx_cb(hdr, data, len, ctx->rx_user_data);
	}
}

static struct n2k_rx_slot *find_or_alloc_slot(struct n2k_ctx *ctx, uint8_t src,
					      uint32_t pgn, int64_t now_ms, bool allow_alloc)
{
	int free_idx = -1;
	int oldest_idx = 0;

	for (int i = 0; i < (int)ARRAY_SIZE(ctx->rx_slots); i++) {
		struct n2k_rx_slot *s = &ctx->rx_slots[i];

		if (s->active && (now_ms - s->last_ms) > N2K_FP_TIMEOUT_MS) {
			s->active = false;
		}
		if (s->active && s->src == src && s->pgn == pgn) {
			return s;
		}
		if (!s->active && free_idx < 0) {
			free_idx = i;
		}
		if (s->last_ms < ctx->rx_slots[oldest_idx].last_ms) {
			oldest_idx = i;
		}
	}

	if (!allow_alloc) {
		return NULL;
	}
	return &ctx->rx_slots[(free_idx >= 0) ? free_idx : oldest_idx];
}

int n2k_rx_process_frame(struct n2k_ctx *ctx, const struct can_frame *frame)
{
	struct n2k_header hdr;
	int64_t now_ms;

	if (ctx == NULL || frame == NULL || (frame->flags & CAN_FRAME_IDE) == 0U) {
		return -EINVAL;
	}

	n2k_unpack_can_id(frame->id, &hdr);
	if (!n2k_is_fast_packet_pgn(hdr.pgn)) {
		n2k_handle_complete_pgn(ctx, &hdr, frame->data, frame->dlc);
		return 1;
	}

	if (frame->dlc < 2U) {
		return -EBADMSG;
	}

	now_ms = k_uptime_get();
	uint8_t seq = (uint8_t)((frame->data[0] >> 5) & 0x07U);
	uint8_t idx = (uint8_t)(frame->data[0] & 0x1FU);

	if (idx == 0U) {
		uint8_t total_len = frame->data[1];

		if (total_len == 0U || total_len > N2K_MAX_FAST_PACKET_LEN) {
			return -EMSGSIZE;
		}

		struct n2k_rx_slot *s = find_or_alloc_slot(ctx, hdr.src, hdr.pgn, now_ms, true);
		uint8_t copy_n = (uint8_t)((total_len < 6U) ? total_len : 6U);

		if ((uint8_t)(frame->dlc - 2U) < copy_n) {
			copy_n = (uint8_t)(frame->dlc - 2U);
		}
		memset(s, 0, sizeof(*s));
		s->active = true;
		s->src = hdr.src;
		s->dst = hdr.dst;
		s->priority = hdr.priority;
		s->pgn = hdr.pgn;
		s->seq = seq;
		s->expected_len = total_len;
		s->received_len = copy_n;
		s->next_frame = 1U;
		s->last_ms = now_ms;
		memcpy(s->buf, &frame->data[2], copy_n);

		if (s->received_len >= s->expected_len) {
			uint8_t out_len = s->expected_len;

			s->active = false;
			n2k_handle_complete_pgn(ctx, &hdr, s->buf, out_len);
			return 1;
		}
		return 0;
	}

	struct n2k_rx_slot *s = find_or_alloc_slot(ctx, hdr.src, hdr.pgn, now_ms, false);

	if (s == NULL || s->seq != seq || s->next_frame != idx) {
		return -EPROTO;
	}

	uint8_t rem = (uint8_t)(s->expected_len - s->received_len);
	uint8_t copy_n = (uint8_t)((rem < 7U) ? rem : 7U);

	if ((uint8_t)(frame->dlc - 1U) < copy_n) {
		copy_n = (uint8_t)(frame->dlc - 1U);
	}
	memcpy(&s->buf[s->received_len], &frame->data[1], copy_n);
	s->received_len = (uint8_t)(s->received_len + copy_n);
	s->next_frame++;
	s->last_ms = now_ms;

	if (s->received_len >= s->expected_len) {
		uint8_t out_len = s->expected_len;

		s->active = false;
		n2k_handle_complete_pgn(ctx, &hdr, s->buf, out_len);
		return 1;
	}
	return 0;
}
