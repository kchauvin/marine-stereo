/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_N2K_N2K_CAN_H_
#define MARINE_STEREO_N2K_N2K_CAN_H_

#include <stdbool.h>
#include <stdint.h>
#include <zephyr/device.h>
#include <zephyr/drivers/can.h>

#ifdef __cplusplus
extern "C" {
#endif

#define N2K_MAX_FAST_PACKET_LEN  223U
#define N2K_ADDR_BROADCAST       0xFFU
#define N2K_DEFAULT_SRC_ADDR     38U
#define N2K_MFG_FUSION           419U
#define N2K_INDUSTRY_MARINE      4U
#define N2K_DEV_CLASS_ENT        85U
#define N2K_DEV_FUNC_AUDIO       130U

#define N2K_PGN_ISO_ACK          59392U
#define N2K_PGN_ISO_REQUEST      59904U
#define N2K_PGN_ADDRESS_CLAIM    60928U
#define N2K_PGN_FUSION_CMD       126720U
#define N2K_PGN_PRODUCT_INFO     126996U
#define N2K_PGN_FUSION_STATUS    130820U

struct n2k_header {
	uint8_t priority;
	uint32_t pgn;
	uint8_t src;
	uint8_t dst;
};

struct n2k_rx_slot {
	bool active;
	uint8_t src;
	uint8_t dst;
	uint8_t priority;
	uint32_t pgn;
	uint8_t seq;
	uint8_t expected_len;
	uint8_t received_len;
	uint8_t next_frame;
	int64_t last_ms;
	uint8_t buf[N2K_MAX_FAST_PACKET_LEN];
};

typedef void (*n2k_pgn_cb_t)(const struct n2k_header *hdr,
			     const uint8_t *data, uint8_t len,
			     void *user_data);

struct n2k_ctx {
	const struct device *can_dev;
	uint8_t src_addr;
	uint64_t iso_name;
	uint8_t fp_seq[4];
	struct n2k_rx_slot rx_slots[4];
	n2k_pgn_cb_t rx_cb;
	void *rx_user_data;
};

uint32_t n2k_pack_can_id(uint8_t priority, uint32_t pgn, uint8_t src, uint8_t dst);
void n2k_unpack_can_id(uint32_t can_id, struct n2k_header *hdr);
uint64_t n2k_build_iso_name(uint32_t unique_num, uint16_t mfg_code,
			    uint8_t dev_func, uint8_t dev_class,
			    uint8_t industry_group, bool arbitrary_addr);

int n2k_init(struct n2k_ctx *ctx, const struct device *can_dev,
	     uint8_t src_addr, uint32_t unique_num,
	     n2k_pgn_cb_t rx_cb, void *user_data);
int n2k_send_single_frame(struct n2k_ctx *ctx, uint8_t priority, uint32_t pgn,
			  uint8_t dst, const uint8_t *data, uint8_t len);
int n2k_send_fast_packet(struct n2k_ctx *ctx, uint8_t priority, uint32_t pgn,
			 uint8_t dst, const uint8_t *data, uint8_t len);
int n2k_send_address_claim(struct n2k_ctx *ctx);
int n2k_send_product_info(struct n2k_ctx *ctx);
bool n2k_is_fast_packet_pgn(uint32_t pgn);
int n2k_rx_process_frame(struct n2k_ctx *ctx, const struct can_frame *frame);

#ifdef __cplusplus
}
#endif

#endif /* MARINE_STEREO_N2K_N2K_CAN_H_ */
