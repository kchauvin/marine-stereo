/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/drivers/adc/adc_emul.h>
#include <zephyr/drivers/can.h>
#include <zephyr/drivers/eeprom.h>
#include <zephyr/drivers/emul.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>
#include <marine_stereo/drivers/bm83.h>
#include <marine_stereo/drivers/pcm1862.h>
#include <marine_stereo/drivers/tas6584.h>
#include <marine_stereo/drivers/tef6686.h>
#include <marine_stereo/n2k/fusion_link.h>
#include <marine_stereo/n2k/n2k_can.h>
#include <marine_stereo/stereo_core.h>

extern int hw_monitor_init(void);
extern void hw_monitor_poll(void);

static const struct device *const can_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));
static const struct device *const dev_fram = DEVICE_DT_GET(DT_ALIAS(eeprom_0));
static const struct device *const dev_gpio0 = DEVICE_DT_GET(DT_NODELABEL(gpio0));
static const struct device *const dev_adc0 = DEVICE_DT_GET(DT_NODELABEL(adc0));
static const struct emul *const emul_amp = EMUL_DT_GET(DT_NODELABEL(tas6584));
static const struct emul *const emul_adc = EMUL_DT_GET(DT_NODELABEL(pcm1862));

CAN_MSGQ_DEFINE(test_rx_q, 128);
static struct n2k_ctx g_n2k;
static struct n2k_ctx g_mfd_rx;

static uint8_t rx_vol_z1;
static uint8_t rx_vol_z2;
static bool rx_got_volumes;
static bool rx_got_tuner;
static uint32_t rx_tuner_freq;
static bool rx_got_track;
static char rx_track[64];
static bool rx_got_mute;
static bool rx_muted;

static void on_mfd_status(const struct n2k_header *hdr, const uint8_t *data,
			  uint8_t len, void *user_data)
{
	ARG_UNUSED(user_data);

	if (hdr->pgn == N2K_PGN_FUSION_STATUS && len >= 4 &&
	    data[0] == FUSION_HDR_B0 && data[1] == FUSION_HDR_B1) {
		uint16_t mid = (uint16_t)data[2] | ((uint16_t)data[3] << 8);

		if (mid == FUSION_MSG_VOLUMES && len >= 6) {
			rx_vol_z1 = data[4];
			rx_vol_z2 = data[5];
			rx_got_volumes = true;
		} else if (mid == FUSION_MSG_TUNER && len >= 10) {
			rx_tuner_freq = (uint32_t)data[6] | ((uint32_t)data[7] << 8) |
					((uint32_t)data[8] << 16) | ((uint32_t)data[9] << 24);
			rx_got_tuner = true;
		} else if (mid == FUSION_MSG_TRACK_NAME && len >= 11) {
			uint8_t slen = data[9];

			if (slen < sizeof(rx_track) && (10U + slen) <= len) {
				memcpy(rx_track, &data[10], slen);
				rx_track[slen] = '\0';
				rx_got_track = true;
			}
		} else if (mid == FUSION_MSG_MUTE && len >= 5) {
			rx_muted = (data[4] == FUSION_MUTE_ON);
			rx_got_mute = true;
		}
	}
}

static void on_stereo_cmd(const struct n2k_header *hdr, const uint8_t *data,
			  uint8_t len, void *user_data)
{
	ARG_UNUSED(user_data);

	if (hdr->pgn == N2K_PGN_FUSION_CMD &&
	    (hdr->dst == N2K_ADDR_BROADCAST || hdr->dst == g_n2k.src_addr)) {
		struct fusion_cmd cmd;
		bool bcast = false;

		if (fusion_link_handle_pgn126720(data, len, &cmd) == 0) {
			zassert_ok(stereo_core_handle_fusion_cmd(&cmd, &bcast));
			if (bcast) {
				zassert_ok(stereo_core_broadcast_status());
			}
		}
	}
}

static void pump_can(void)
{
	struct can_frame f;

	while (k_msgq_get(&test_rx_q, &f, K_MSEC(10)) == 0) {
		(void)n2k_rx_process_frame(&g_n2k, &f);
		(void)n2k_rx_process_frame(&g_mfd_rx, &f);
	}
}

static void *suite_setup(void)
{
	struct can_filter ext_filter = {
		.flags = CAN_FILTER_IDE,
		.id = 0U,
		.mask = 0U,
	};

	zassert_true(device_is_ready(can_dev));
	zassert_ok(can_set_mode(can_dev, CAN_MODE_LOOPBACK));
	zassert_ok(can_set_bitrate(can_dev, 250000));
	zassert_ok(can_start(can_dev));
	zassert_true(can_add_rx_filter_msgq(can_dev, &test_rx_q, &ext_filter) >= 0);

	zassert_ok(n2k_init(&g_n2k, can_dev, N2K_DEFAULT_SRC_ADDR, 0x000123U, on_stereo_cmd, NULL));
	zassert_ok(n2k_init(&g_mfd_rx, can_dev, 10U, 0x000456U, on_mfd_status, NULL));
	stereo_core_register_n2k(&g_n2k);

	zassert_ok(stereo_core_init());
	zassert_ok(hw_monitor_init());
	return NULL;
}

static void before_each(void *fixture)
{
	ARG_UNUSED(fixture);
	k_msgq_purge(&test_rx_q);
	rx_got_volumes = false;
	rx_got_tuner = false;
	rx_got_track = false;
	rx_got_mute = false;
	zassert_ok(emul_tas6584_inject_fault(emul_amp, 0x00U));
	(void)gpio_emul_input_set(dev_gpio0, 1, 1); /* /HW_MUTE inactive (high) */
	(void)gpio_emul_input_set(dev_gpio0, 2, 1); /* REM_FAULT inactive (high) */
	hw_monitor_poll();
	zassert_ok(stereo_core_set_power(true));
	zassert_ok(stereo_core_set_mute(false));
}

ZTEST(stereo_suite, test_n2k_can_id_and_fast_packet)
{
	struct n2k_header hdr;
	uint32_t id_pdu1 = n2k_pack_can_id(3U, N2K_PGN_FUSION_CMD, 10U, 38U);
	uint32_t id_pdu2 = n2k_pack_can_id(6U, N2K_PGN_FUSION_STATUS, 38U, 0xFFU);

	n2k_unpack_can_id(id_pdu1, &hdr);
	zassert_equal(hdr.priority, 3U);
	zassert_equal(hdr.pgn, N2K_PGN_FUSION_CMD);
	zassert_equal(hdr.src, 10U);
	zassert_equal(hdr.dst, 38U);

	n2k_unpack_can_id(id_pdu2, &hdr);
	zassert_equal(hdr.priority, 6U);
	zassert_equal(hdr.pgn, N2K_PGN_FUSION_STATUS);
	zassert_equal(hdr.src, 38U);
	zassert_equal(hdr.dst, 0xFFU);
}

ZTEST(stereo_suite, test_fusion_cmd_loopback_to_tas6584_and_tef6686)
{
	struct n2k_ctx mfd_tx;
	uint8_t buf[16];
	uint8_t reg_val = 0U;
	struct stereo_state st;

	zassert_ok(n2k_init(&mfd_tx, can_dev, 10U, 0x000999U, NULL, NULL));

	/* Set Zone 0 volume to 18 via PGN 126720 */
	int n = fusion_link_encode_cmd_set_zone_vol(buf, sizeof(buf), 0U, 18U);

	zassert_ok(n2k_send_fast_packet(&mfd_tx, 3U, N2K_PGN_FUSION_CMD,
					N2K_DEFAULT_SRC_ADDR, buf, (uint8_t)n));
	pump_can();
	pump_can();

	zassert_ok(emul_tas6584_get_reg(emul_amp, 0x05U, &reg_val));
	zassert_equal(reg_val, 155U, "reg_val=%u (n=%d, rx_vol=%u, got=%d)",
		      reg_val, n, rx_vol_z1, rx_got_volumes);
	zassert_true(rx_got_volumes);
	zassert_equal(rx_vol_z1, 18U);

	/* Tune FM directly to 103700 kHz via PGN 126720 */
	n = fusion_link_encode_cmd_tuner(buf, sizeof(buf), 0U,
					 FUSION_TUNER_TUNE_DIRECT, 103700U);
	zassert_ok(n2k_send_fast_packet(&mfd_tx, 3U, N2K_PGN_FUSION_CMD,
					N2K_DEFAULT_SRC_ADDR, buf, (uint8_t)n));
	pump_can();
	pump_can();

	stereo_core_get_state(&st);
	zassert_equal(st.fm.freq_khz, 103700U);
	zassert_true(rx_got_tuner);
	zassert_equal(rx_tuner_freq, 103700U);
}

ZTEST(stereo_suite, test_fram_persistence_and_crc_recovery)
{
	struct stereo_state st;
	uint8_t bad_byte = 0xAAU;

	zassert_ok(stereo_core_set_source(STEREO_SRC_AUX));
	zassert_ok(stereo_core_set_zone_volume(0U, 15U));
	zassert_ok(stereo_core_set_zone_volume(1U, 11U));
	zassert_ok(stereo_core_set_aux_gain(6));
	zassert_ok(stereo_core_tune_fm(91300U));
	zassert_ok(stereo_core_save_settings());

	/* Mutate RAM state, reload from FRAM, verify restored */
	zassert_ok(stereo_core_set_zone_volume(0U, 2U));
	zassert_ok(stereo_core_load_settings());
	stereo_core_get_state(&st);
	zassert_equal(st.source, STEREO_SRC_AUX);
	zassert_equal(st.zones[0].volume, 15U);
	zassert_equal(st.zones[1].volume, 11U);
	zassert_equal(st.aux_gain_db, 6);
	zassert_equal(st.fm.freq_khz, 91300U);

	/* Corrupt one byte inside FRAM record and verify CRC rejection */
	zassert_ok(eeprom_write(dev_fram, STEREO_FRAM_OFFSET + 8U, &bad_byte, 1));
	zassert_equal(stereo_core_load_settings(), -EILSEQ);
}

ZTEST(stereo_suite, test_hw_mute_fault_injection_and_adc_telemetry)
{
	uint8_t mute_reg = 0U;
	struct stereo_state st;

	/* Trigger /HW_MUTE (gpio0 pin 1 is ACTIVE_LOW -> physical 0 asserts fault) */
	zassert_ok(gpio_emul_input_set(dev_gpio0, 1, 0));
	hw_monitor_poll();
	stereo_core_get_state(&st);
	zassert_true(st.hw_mute_active);
	zassert_ok(emul_tas6584_get_reg(emul_amp, 0x04U, &mute_reg));
	zassert_equal(mute_reg, 0xAAU);

	/* Release /HW_MUTE and inject TAS6584 overtemp fault */
	zassert_ok(gpio_emul_input_set(dev_gpio0, 1, 1));
	zassert_ok(emul_tas6584_inject_fault(emul_amp, TAS6584_FAULT_OVERTEMP));
	hw_monitor_poll();
	stereo_core_get_state(&st);
	zassert_false(st.hw_mute_active);
	zassert_equal(st.amp_fault_mask, TAS6584_FAULT_OVERTEMP);
	zassert_ok(emul_tas6584_get_reg(emul_amp, 0x04U, &mute_reg));
	zassert_equal(mute_reg, 0xAAU);

	/* Inject ADC values: VBAT=540 mV -> 13.50 V, ANT=330 mV -> 60 mA, TEMP=900 mV -> 25.0 C */
	zassert_ok(adc_emul_const_value_set(dev_adc0, 0, 540U));
	zassert_ok(adc_emul_const_value_set(dev_adc0, 1, 330U));
	zassert_ok(adc_emul_const_value_set(dev_adc0, 2, 900U));
	hw_monitor_poll();
	stereo_core_get_state(&st);
	zassert_within(st.vbat_mv, 13500U, 150U);
	zassert_within(st.ant_ma, 60U, 5U);
	zassert_within(st.amp_temp_dc, 250, 15);
}

ZTEST(stereo_suite, test_aux_gain_and_bm83_metadata_to_n2k)
{
	uint8_t pga_reg = 0U;
	struct bm83_state bt = {
		.connected = true,
		.play_status = BM83_PLAY_PLAYING,
		.title = "Saltwater Echo",
		.artist = "Puget Sound",
		.album = "Open Helm",
		.duration_s = 180U,
		.position_s = 25U,
	};

	zassert_ok(stereo_core_set_aux_gain(12));
	zassert_ok(emul_pcm1862_get_reg(emul_adc, 0x01U, &pga_reg));
	zassert_equal(pga_reg, 24U); /* 12 dB * 2 steps/dB */

	zassert_ok(stereo_core_set_source(STEREO_SRC_BT));
	zassert_ok(stereo_core_bt_inject_state(&bt));
	pump_can();
	zassert_true(rx_got_track);
	zassert_str_equal(rx_track, "Saltwater Echo");
}

ZTEST_SUITE(stereo_suite, NULL, suite_setup, before_each, NULL, NULL);
