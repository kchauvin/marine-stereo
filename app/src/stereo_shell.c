/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <stdlib.h>
#include <string.h>
#include <zephyr/shell/shell.h>
#include <marine_stereo/drivers/bm83.h>
#include <marine_stereo/n2k/fusion_link.h>
#include <marine_stereo/stereo_core.h>

extern struct n2k_ctx *app_get_n2k_ctx(void);

static int cmd_status(const struct shell *sh, size_t argc, char **argv)
{
	struct stereo_state st;

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	stereo_core_get_state(&st);

	shell_print(sh, "Power: %s | Source: %s | Mute: %s (HW_MUTE=%d, AMP_FAULT=0x%02x, REM_FAULT=%d)",
		    st.power_on ? "ON" : "OFF",
		    stereo_source_name(st.source),
		    st.global_mute ? "ON" : "OFF",
		    st.hw_mute_active ? 1 : 0,
		    st.amp_fault_mask,
		    st.rem_fault_active ? 1 : 0);
	shell_print(sh, "Zone 0 (%s): %u/%u | Zone 1 (%s): %u/%u | Aux Gain: %d dB",
		    st.zones[0].name, st.zones[0].volume, st.zones[0].limit,
		    st.zones[1].name, st.zones[1].volume, st.zones[1].limit,
		    st.aux_gain_db);
	shell_print(sh, "FM: %u.%u MHz (RSSI=%u, %s) PS='%s' RT='%s'",
		    st.fm.freq_khz / 1000U, (st.fm.freq_khz % 1000U) / 100U,
		    st.fm.rssi, st.fm.stereo ? "STEREO" : "MONO",
		    st.fm.rds_ps, st.fm.rds_rt);
	shell_print(sh, "BT: connected=%d status=%d '%s' - '%s' (%s)",
		    st.bt.connected ? 1 : 0, (int)st.bt.play_status,
		    st.bt.title, st.bt.artist, st.bt.album);
	shell_print(sh, "Telemetry: VBAT=%u.%02u V | ANT=%u mA | TEMP=%d.%d C",
		    st.vbat_mv / 1000U, (st.vbat_mv % 1000U) / 10U,
		    st.ant_ma,
		    st.amp_temp_dc / 10, abs(st.amp_temp_dc % 10));
	return 0;
}

static int cmd_power(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 2) {
		return -EINVAL;
	}
	bool on = (strcmp(argv[1], "on") == 0);
	int ret = stereo_core_set_power(on);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "Power -> %s (ret=%d)", on ? "ON" : "OFF", ret);
	return ret;
}

static int cmd_source(const struct shell *sh, size_t argc, char **argv)
{
	enum stereo_source src;

	if (argc < 2) {
		return -EINVAL;
	}
	if (strcmp(argv[1], "fm") == 0) {
		src = STEREO_SRC_FM;
	} else if (strcmp(argv[1], "bt") == 0) {
		src = STEREO_SRC_BT;
	} else if (strcmp(argv[1], "aux") == 0) {
		src = STEREO_SRC_AUX;
	} else {
		shell_error(sh, "Usage: stereo source <fm|bt|aux>");
		return -EINVAL;
	}

	int ret = stereo_core_set_source(src);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "Source -> %s (ret=%d)", stereo_source_name(src), ret);
	return ret;
}

static int cmd_vol(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 3) {
		return -EINVAL;
	}
	uint8_t z = (uint8_t)strtoul(argv[1], NULL, 10);
	uint8_t v = (uint8_t)strtoul(argv[2], NULL, 10);
	int ret = stereo_core_set_zone_volume(z, v);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "Zone %u volume -> %u (ret=%d)", z, v, ret);
	return ret;
}

static int cmd_mute(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 2) {
		return -EINVAL;
	}
	bool muted = (strcmp(argv[1], "on") == 0);
	int ret = stereo_core_set_mute(muted);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "Mute -> %s (ret=%d)", muted ? "ON" : "OFF", ret);
	return ret;
}

static int cmd_fm_tune(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 2) {
		return -EINVAL;
	}
	uint32_t khz = (uint32_t)strtoul(argv[1], NULL, 10);
	int ret = stereo_core_tune_fm(khz);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "FM tune %u kHz (ret=%d)", khz, ret);
	return ret;
}

static int cmd_fm_seek(const struct shell *sh, size_t argc, char **argv)
{
	uint32_t found = 0U;
	bool up = (argc < 2) || (strcmp(argv[1], "up") == 0);
	int ret = stereo_core_seek_fm(up, &found);

	(void)stereo_core_broadcast_status();
	shell_print(sh, "FM seek %s -> %u kHz (ret=%d)", up ? "UP" : "DOWN", found, ret);
	return ret;
}

static int cmd_aux_gain(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 2) {
		return -EINVAL;
	}
	int8_t db = (int8_t)strtol(argv[1], NULL, 10);
	int ret = stereo_core_set_aux_gain(db);

	shell_print(sh, "Aux gain -> %d dB (ret=%d)", db, ret);
	return ret;
}

static int cmd_bt_play(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_bt_cmd(BM83_CMD_PLAY);

	shell_print(sh, "BT PLAY (ret=%d)", ret);
	return ret;
}

static int cmd_bt_pause(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_bt_cmd(BM83_CMD_PAUSE);

	shell_print(sh, "BT PAUSE (ret=%d)", ret);
	return ret;
}

static int cmd_bt_next(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_bt_cmd(BM83_CMD_NEXT);

	shell_print(sh, "BT NEXT (ret=%d)", ret);
	return ret;
}

static int cmd_bt_prev(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_bt_cmd(BM83_CMD_PREV);

	shell_print(sh, "BT PREV (ret=%d)", ret);
	return ret;
}

static int cmd_bt_meta(const struct shell *sh, size_t argc, char **argv)
{
	struct bm83_state bt = {0};

	if (argc < 4) {
		shell_error(sh, "Usage: stereo bt meta <title> <artist> <album>");
		return -EINVAL;
	}
	bt.connected = true;
	bt.play_status = BM83_PLAY_PLAYING;
	strncpy(bt.title, argv[1], sizeof(bt.title) - 1U);
	strncpy(bt.artist, argv[2], sizeof(bt.artist) - 1U);
	strncpy(bt.album, argv[3], sizeof(bt.album) - 1U);
	bt.duration_s = 215U;
	bt.position_s = 42U;
	int ret = stereo_core_bt_inject_state(&bt);

	shell_print(sh, "BT meta injected (ret=%d)", ret);
	return ret;
}

static int cmd_save(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_save_settings();

	shell_print(sh, "FRAM save (ret=%d)", ret);
	return ret;
}

static int cmd_fault(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 3) {
		shell_error(sh, "Usage: stereo fault <hw_mute|amp> <0|1>");
		return -EINVAL;
	}
	int val = (int)strtol(argv[2], NULL, 0);

	if (strcmp(argv[1], "hw_mute") == 0) {
		(void)stereo_core_set_hw_mute(val != 0);
	} else if (strcmp(argv[1], "amp") == 0) {
		(void)stereo_core_set_amp_fault((uint8_t)val);
	} else {
		return -EINVAL;
	}
	(void)stereo_core_broadcast_status();
	shell_print(sh, "Fault %s -> %d", argv[1], val);
	return 0;
}

static int cmd_n2k_claim(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	int ret = (ctx != NULL) ? n2k_send_address_claim(ctx) : -ENODEV;

	shell_print(sh, "N2K Address Claim TX (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_status(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	int ret = stereo_core_broadcast_status();

	shell_print(sh, "N2K Fusion-Link status broadcast (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_vol(const struct shell *sh, size_t argc, char **argv)
{
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	uint8_t buf[8];

	if (ctx == NULL || argc < 3) {
		return -EINVAL;
	}
	int n = fusion_link_encode_cmd_set_zone_vol(buf, sizeof(buf),
						    (uint8_t)strtoul(argv[1], NULL, 10),
						    (uint8_t)strtoul(argv[2], NULL, 10));
	int ret = n2k_send_fast_packet(ctx, 3U, N2K_PGN_FUSION_CMD,
				       ctx->src_addr, buf, (uint8_t)n);
	shell_print(sh, "N2K PGN 126720 SetZoneVol TX (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_source(const struct shell *sh, size_t argc, char **argv)
{
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	uint8_t buf[8];

	if (ctx == NULL || argc < 2) {
		return -EINVAL;
	}
	int n = fusion_link_encode_cmd_set_source(buf, sizeof(buf),
						  (uint8_t)strtoul(argv[1], NULL, 10));
	int ret = n2k_send_fast_packet(ctx, 3U, N2K_PGN_FUSION_CMD,
				       ctx->src_addr, buf, (uint8_t)n);
	shell_print(sh, "N2K PGN 126720 SetSource TX (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_mute(const struct shell *sh, size_t argc, char **argv)
{
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	uint8_t buf[8];

	if (ctx == NULL || argc < 2) {
		return -EINVAL;
	}
	int n = fusion_link_encode_cmd_set_mute(buf, sizeof(buf), strcmp(argv[1], "on") == 0);
	int ret = n2k_send_fast_packet(ctx, 3U, N2K_PGN_FUSION_CMD,
				       ctx->src_addr, buf, (uint8_t)n);
	shell_print(sh, "N2K PGN 126720 SetMute TX (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_power(const struct shell *sh, size_t argc, char **argv)
{
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	uint8_t buf[8];

	if (ctx == NULL || argc < 2) {
		return -EINVAL;
	}
	int n = fusion_link_encode_cmd_set_power(buf, sizeof(buf), strcmp(argv[1], "on") == 0);
	int ret = n2k_send_fast_packet(ctx, 3U, N2K_PGN_FUSION_CMD,
				       ctx->src_addr, buf, (uint8_t)n);
	shell_print(sh, "N2K PGN 126720 SetPower TX (ret=%d)", ret);
	return ret;
}

static int cmd_n2k_tune(const struct shell *sh, size_t argc, char **argv)
{
	struct n2k_ctx *ctx = app_get_n2k_ctx();
	uint8_t buf[12];

	if (ctx == NULL || argc < 2) {
		return -EINVAL;
	}
	int n = fusion_link_encode_cmd_tuner(buf, sizeof(buf), 0U,
					     FUSION_TUNER_TUNE_DIRECT,
					     (uint32_t)strtoul(argv[1], NULL, 10));
	int ret = n2k_send_fast_packet(ctx, 3U, N2K_PGN_FUSION_CMD,
				       ctx->src_addr, buf, (uint8_t)n);
	shell_print(sh, "N2K PGN 126720 TuneDirect TX (ret=%d)", ret);
	return ret;
}

SHELL_STATIC_SUBCMD_SET_CREATE(sub_fm,
	SHELL_CMD(tune, NULL, "Tune FM frequency in kHz (87500..108000)", cmd_fm_tune),
	SHELL_CMD(seek, NULL, "Seek FM <up|down>", cmd_fm_seek),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_aux,
	SHELL_CMD(gain, NULL, "Set Aux ADC PGA gain in dB (-12..+32)", cmd_aux_gain),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bt,
	SHELL_CMD(play, NULL, "BT play", cmd_bt_play),
	SHELL_CMD(pause, NULL, "BT pause", cmd_bt_pause),
	SHELL_CMD(next, NULL, "BT next track", cmd_bt_next),
	SHELL_CMD(prev, NULL, "BT previous track", cmd_bt_prev),
	SHELL_CMD(meta, NULL, "Inject metadata: <title> <artist> <album>", cmd_bt_meta),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_n2k,
	SHELL_CMD(claim, NULL, "Send ISO Address Claim (PGN 60928)", cmd_n2k_claim),
	SHELL_CMD(status, NULL, "Broadcast Fusion-Link status (PGN 130820)", cmd_n2k_status),
	SHELL_CMD(vol, NULL, "Send PGN 126720 SetZoneVol <zone> <vol>", cmd_n2k_vol),
	SHELL_CMD(source, NULL, "Send PGN 126720 SetSource <0|1|2>", cmd_n2k_source),
	SHELL_CMD(mute, NULL, "Send PGN 126720 SetMute <on|off>", cmd_n2k_mute),
	SHELL_CMD(power, NULL, "Send PGN 126720 SetPower <on|off>", cmd_n2k_power),
	SHELL_CMD(tune, NULL, "Send PGN 126720 TuneDirect <khz>", cmd_n2k_tune),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_stereo,
	SHELL_CMD(status, NULL, "Show full stereo state", cmd_status),
	SHELL_CMD(power, NULL, "Set power <on|off>", cmd_power),
	SHELL_CMD(source, NULL, "Set source <fm|bt|aux>", cmd_source),
	SHELL_CMD(vol, NULL, "Set zone volume <0|1> <0..24>", cmd_vol),
	SHELL_CMD(mute, NULL, "Set global mute <on|off>", cmd_mute),
	SHELL_CMD(fm, &sub_fm, "FM tuner commands", NULL),
	SHELL_CMD(aux, &sub_aux, "Aux-In ADC commands", NULL),
	SHELL_CMD(bt, &sub_bt, "Bluetooth BM83 commands", NULL),
	SHELL_CMD(save, NULL, "Persist settings to FRAM", cmd_save),
	SHELL_CMD(fault, NULL, "Inject fault <hw_mute|amp> <0|1>", cmd_fault),
	SHELL_CMD(n2k, &sub_n2k, "NMEA 2000 / Fusion-Link commands", NULL),
	SHELL_SUBCMD_SET_END
);

SHELL_CMD_REGISTER(stereo, &sub_stereo, "Open Marine Stereo control & simulation shell", NULL);
