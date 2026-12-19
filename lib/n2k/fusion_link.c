/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <errno.h>
#include <string.h>
#include <zephyr/sys/byteorder.h>
#include <marine_stereo/n2k/fusion_link.h>

static void put_hdr(uint8_t *buf, uint16_t id)
{
	buf[0] = FUSION_HDR_B0;
	buf[1] = FUSION_HDR_B1;
	sys_put_le16(id, &buf[2]);
}

static bool check_hdr(const uint8_t *data, uint8_t len)
{
	return (len >= 4U && data[0] == FUSION_HDR_B0 && data[1] == FUSION_HDR_B1);
}

int fusion_link_encode_string_lz(uint8_t *dst, size_t max_len, const char *str)
{
	const char *s = (str != NULL) ? str : "";
	size_t slen = strlen(s);

	if (slen > 64U) {
		slen = 64U;
	}
	/* canboat STRING_LZ: [byte_len_excl_len_and_nul, bytes..., 0x00] */
	if (max_len < (slen + 2U)) {
		return -ENOMEM;
	}

	dst[0] = (uint8_t)slen;
	if (slen > 0U) {
		memcpy(&dst[1], s, slen);
	}
	dst[1U + slen] = 0x00U;
	return (int)(slen + 2U);
}

int fusion_link_handle_pgn126720(const uint8_t *data, uint8_t len, struct fusion_cmd *out)
{
	if (data == NULL || out == NULL || !check_hdr(data, len)) {
		return -EBADMSG;
	}

	memset(out, 0, sizeof(*out));
	out->prop_id = sys_get_le16(&data[2]);

	switch (out->prop_id) {
	case FUSION_CMD_REQUEST_STATUS:
		return 0;
	case FUSION_CMD_SET_SOURCE:
		if (len < 5U) {
			return -EMSGSIZE;
		}
		out->source_id = data[4];
		return 0;
	case FUSION_CMD_MEDIA_CONTROL:
		if (len < 6U) {
			return -EMSGSIZE;
		}
		out->media.source_id = data[4];
		out->media.command = data[5];
		return 0;
	case FUSION_CMD_TUNER_COMMAND:
		if (len < 6U) {
			return -EMSGSIZE;
		}
		out->tuner.source_id = data[4];
		out->tuner.command = data[5];
		if (len >= 10U) {
			out->tuner.freq_khz = sys_get_le32(&data[6]);
		}
		return 0;
	case FUSION_CMD_SET_MUTE:
		if (len < 5U) {
			return -EMSGSIZE;
		}
		out->mute_cmd = data[4];
		return 0;
	case FUSION_CMD_SET_VOLUME_LIMIT:
	case FUSION_CMD_SET_ZONE_VOLUME:
		if (len < 6U) {
			return -EMSGSIZE;
		}
		out->zone_val.zone = data[4];
		out->zone_val.value = data[5];
		return 0;
	case FUSION_CMD_SET_ALL_VOLUMES:
		if (len < 8U) {
			return -EMSGSIZE;
		}
		memcpy(out->all_vols, &data[4], 4U);
		return 0;
	case FUSION_CMD_SET_POWER:
		if (len < 5U) {
			return -EMSGSIZE;
		}
		out->power_state = data[4];
		return 0;
	default:
		return -ENOTSUP;
	}
}

/* ---------------- PGN 130820 Status Encoders ---------------- */

int fusion_link_encode_power(uint8_t *buf, size_t max_len, bool on)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_POWER_STATE);
	buf[4] = on ? FUSION_POWER_ON : FUSION_POWER_OFF;
	return 5;
}

int fusion_link_encode_mute(uint8_t *buf, size_t max_len, bool muted)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_MUTE);
	buf[4] = muted ? FUSION_MUTE_ON : FUSION_MUTE_OFF;
	return 5;
}

int fusion_link_encode_volumes(uint8_t *buf, size_t max_len, uint8_t z1, uint8_t z2)
{
	if (max_len < 8U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_VOLUMES);
	buf[4] = z1;
	buf[5] = z2;
	buf[6] = 0xFFU;
	buf[7] = 0xFFU;
	return 8;
}

int fusion_link_encode_volume_limits(uint8_t *buf, size_t max_len, uint8_t l1, uint8_t l2)
{
	if (max_len < 8U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_VOLUME_LIMITS);
	buf[4] = l1;
	buf[5] = l2;
	buf[6] = 0xFFU;
	buf[7] = 0xFFU;
	return 8;
}

int fusion_link_encode_source_count(uint8_t *buf, size_t max_len, uint8_t count)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_SOURCE_COUNT);
	buf[4] = count;
	return 5;
}

int fusion_link_encode_source(uint8_t *buf, size_t max_len, uint8_t src_id,
			      uint8_t cur_src_id, uint8_t src_type, const char *name)
{
	int slen;

	if (max_len < 10U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_SOURCE);
	buf[4] = src_id;
	buf[5] = cur_src_id;
	buf[6] = src_type;
	buf[7] = 0x00U;
	slen = fusion_link_encode_string_lz(&buf[8], max_len - 8U, name);
	if (slen < 0) {
		return slen;
	}
	return 8 + slen;
}

int fusion_link_encode_device_name(uint8_t *buf, size_t max_len, const char *name)
{
	int slen;

	if (max_len < 6U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_DEVICE_NAME);
	slen = fusion_link_encode_string_lz(&buf[4], max_len - 4U, name);
	if (slen < 0) {
		return slen;
	}
	return 4 + slen;
}

int fusion_link_encode_zone_name(uint8_t *buf, size_t max_len, uint8_t zone, const char *name)
{
	int slen;

	if (max_len < 7U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_ZONE_NAME);
	buf[4] = zone;
	slen = fusion_link_encode_string_lz(&buf[5], max_len - 5U, name);
	if (slen < 0) {
		return slen;
	}
	return 5 + slen;
}

int fusion_link_encode_media(uint8_t *buf, size_t max_len, uint8_t src_id,
			     uint16_t play_status, uint32_t len_s, uint32_t pos_s)
{
	if (max_len < 23U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_MEDIA);
	buf[4] = src_id;
	sys_put_le16(play_status, &buf[5]);
	sys_put_le32(1U, &buf[7]);     /* Track # */
	sys_put_le32(1U, &buf[11]);    /* Track Count */
	sys_put_le32(len_s, &buf[15]); /* Length (s) */
	sys_put_le32(pos_s, &buf[19]); /* Position (s) */
	return 23;
}

int fusion_link_encode_text(uint8_t *buf, size_t max_len, uint16_t msg_id,
			    uint8_t src_id, uint32_t index, const char *text)
{
	int slen;

	if (max_len < 11U) {
		return -ENOMEM;
	}
	put_hdr(buf, msg_id);
	buf[4] = src_id;
	sys_put_le32(index, &buf[5]);
	slen = fusion_link_encode_string_lz(&buf[9], max_len - 9U, text);
	if (slen < 0) {
		return slen;
	}
	return 9 + slen;
}

int fusion_link_encode_tuner(uint8_t *buf, size_t max_len, uint8_t src_id,
			     uint32_t freq_khz, uint8_t rssi, const char *label)
{
	int slen;

	if (max_len < 13U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_TUNER);
	buf[4] = src_id;
	buf[5] = 0U; /* Scanning = 0 */
	sys_put_le32(freq_khz, &buf[6]);
	buf[10] = rssi;
	slen = fusion_link_encode_string_lz(&buf[11], max_len - 11U, label);
	if (slen < 0) {
		return slen;
	}
	return 11 + slen;
}

int fusion_link_encode_rds(uint8_t *buf, size_t max_len, uint8_t src_id,
			   uint8_t rds_type, uint8_t pty, const char *rds_text)
{
	int slen;

	if (max_len < 9U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_MSG_RDS_DATA);
	buf[4] = src_id;
	buf[5] = rds_type;
	buf[6] = pty;
	slen = fusion_link_encode_string_lz(&buf[7], max_len - 7U, rds_text);
	if (slen < 0) {
		return slen;
	}
	return 7 + slen;
}

/* ---------------- PGN 126720 Command Encoders ---------------- */

int fusion_link_encode_cmd_request_status(uint8_t *buf, size_t max_len)
{
	if (max_len < 4U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_REQUEST_STATUS);
	return 4;
}

int fusion_link_encode_cmd_set_power(uint8_t *buf, size_t max_len, bool on)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_SET_POWER);
	buf[4] = on ? FUSION_POWER_ON : FUSION_POWER_OFF;
	return 5;
}

int fusion_link_encode_cmd_set_mute(uint8_t *buf, size_t max_len, bool muted)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_SET_MUTE);
	buf[4] = muted ? FUSION_MUTE_ON : FUSION_MUTE_OFF;
	return 5;
}

int fusion_link_encode_cmd_set_source(uint8_t *buf, size_t max_len, uint8_t src_id)
{
	if (max_len < 5U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_SET_SOURCE);
	buf[4] = src_id;
	return 5;
}

int fusion_link_encode_cmd_set_zone_vol(uint8_t *buf, size_t max_len, uint8_t zone, uint8_t vol)
{
	if (max_len < 6U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_SET_ZONE_VOLUME);
	buf[4] = zone;
	buf[5] = vol;
	return 6;
}

int fusion_link_encode_cmd_tuner(uint8_t *buf, size_t max_len, uint8_t src_id,
				 uint8_t command, uint32_t freq_khz)
{
	if (max_len < 10U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_TUNER_COMMAND);
	buf[4] = src_id;
	buf[5] = command;
	sys_put_le32(freq_khz, &buf[6]);
	return 10;
}

int fusion_link_encode_cmd_media(uint8_t *buf, size_t max_len, uint8_t src_id, uint8_t command)
{
	if (max_len < 6U) {
		return -ENOMEM;
	}
	put_hdr(buf, FUSION_CMD_MEDIA_CONTROL);
	buf[4] = src_id;
	buf[5] = command;
	return 6;
}

/* ---------------- Broadcast Full Status Snapshot ---------------- */

static int tx_status(struct n2k_ctx *ctx, const uint8_t *buf, int len)
{
	if (len <= 0) {
		return len;
	}
	return n2k_send_fast_packet(ctx, 6U, N2K_PGN_FUSION_STATUS,
				    N2K_ADDR_BROADCAST, buf, (uint8_t)len);
}

int fusion_link_broadcast_status(struct n2k_ctx *ctx, const struct fusion_status_snapshot *st)
{
	uint8_t buf[128];
	int ret = 0;
	int n;

	if (ctx == NULL || st == NULL) {
		return -EINVAL;
	}

	n = fusion_link_encode_power(buf, sizeof(buf), st->power_on);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_mute(buf, sizeof(buf), st->muted);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_volumes(buf, sizeof(buf), st->zone_vol[0], st->zone_vol[1]);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_volume_limits(buf, sizeof(buf), st->zone_limit[0], st->zone_limit[1]);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_device_name(buf, sizeof(buf), st->device_name);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_zone_name(buf, sizeof(buf), 0U, st->zone_name[0]);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_zone_name(buf, sizeof(buf), 1U, st->zone_name[1]);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_source_count(buf, sizeof(buf), 3U);
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_source(buf, sizeof(buf), 0U, st->active_source_id,
				      FUSION_SRC_TYPE_FM, "FM");
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_source(buf, sizeof(buf), 1U, st->active_source_id,
				      FUSION_SRC_TYPE_BT, "Bluetooth");
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_source(buf, sizeof(buf), 2U, st->active_source_id,
				      FUSION_SRC_TYPE_AUX, "Aux In");
	ret |= tx_status(ctx, buf, n);

	n = fusion_link_encode_media(buf, sizeof(buf), st->active_source_id,
				     st->play_status, st->track_len_s, st->track_pos_s);
	ret |= tx_status(ctx, buf, n);

	if (st->active_source_id == 1U) {
		n = fusion_link_encode_text(buf, sizeof(buf), FUSION_MSG_TRACK_NAME,
					    1U, 1U, st->track_title);
		ret |= tx_status(ctx, buf, n);
		n = fusion_link_encode_text(buf, sizeof(buf), FUSION_MSG_ARTIST_NAME,
					    1U, 1U, st->artist);
		ret |= tx_status(ctx, buf, n);
		n = fusion_link_encode_text(buf, sizeof(buf), FUSION_MSG_ALBUM_NAME,
					    1U, 1U, st->album);
		ret |= tx_status(ctx, buf, n);
	}

	n = fusion_link_encode_tuner(buf, sizeof(buf), 0U, st->fm_freq_khz,
				     st->fm_rssi, st->rds_ps);
	ret |= tx_status(ctx, buf, n);

	if (st->rds_rt != NULL && st->rds_rt[0] != '\0') {
		n = fusion_link_encode_rds(buf, sizeof(buf), 0U, 0U, 0U, st->rds_rt);
		ret |= tx_status(ctx, buf, n);
	}

	return ret;
}
