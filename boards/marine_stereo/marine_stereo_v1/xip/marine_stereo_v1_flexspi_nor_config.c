/*
 * Copyright 2018-2022 NXP
 * Copyright 2026 Open Marine Stereo Project
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include "marine_stereo_v1_flexspi_nor_config.h"

#if defined(CONFIG_NXP_IMXRT_BOOT_HEADER) && defined(CONFIG_BOOT_FLEXSPI_NOR)
__attribute__((section(".boot_hdr.conf"), used))

/*
 * ISSI IS25LP128F-JBLE (16 MB / 128 Mbit, 3.3 V QSPI NOR Flash) FCFB:
 * - Quad Input/Output Fast Read (0xEB), 24-bit addressing (0x18),
 *   4+2=6 dummy cycles (IS25LP128F default up to 133 MHz)
 * - DQS loopback via GPIO_SD_B2_05 (floating pad w/ 47 kOhm PD)
 * - Quad Enable via Status Register write (0x01, bit 6 = 0x40)
 */
const flexspi_nor_config_t qspi_flash_config = {
	.mem_config = {
		.tag = FLEXSPI_CFG_BLK_TAG,
		.version = FLEXSPI_CFG_BLK_VERSION,
		.read_sample_clk_src = FLEXSPI_READ_SAMPLE_CLK_LOOPBACK_FROM_DQS_PAD,
		.cs_hold_time = 3u,
		.cs_setup_time = 3u,
		.device_mode_cfg_enable = 1u,
		.device_mode_type = DEVICE_CONFIG_CMD_TYPE_QUAD_ENABLE,
		.wait_time_cfg_commands = 1u,
		.device_mode_seq = {
			.seq_num = 1u,
			.seq_id = 4u,
			.reserved = 0u,
		},
		.device_mode_arg = 0x00000040u, /* IS25LP128F QE bit = SR[6] */
		.device_type = FLEXSPI_DEVICE_TYPE_SERIAL_NOR,
		.sflash_pad_type = SERIAL_FLASH_4_PADS,
		.serial_clk_freq = FLEXSPI_SERIAL_CLK_133MHZ,
		.sflash_a1_size = 16u * 1024u * 1024u,
		.lookup_table = {
			/* [0] Quad I/O Fast Read (0xEB, 24-bit addr, 6 dummy cycles) */
			[0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0xEB,
					      RADDR_SDR, FLEXSPI_4PAD, 0x18),
			[1] = FLEXSPI_LUT_SEQ(MODE8_SDR, FLEXSPI_4PAD, 0x00,
					      DUMMY_SDR, FLEXSPI_4PAD, 0x04),
			[2] = FLEXSPI_LUT_SEQ(READ_SDR, FLEXSPI_4PAD, 0x04,
					      STOP, FLEXSPI_1PAD, 0x00),

			/* [1] Read Status Register (0x05) */
			[4 * 1 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x05,
						      READ_SDR, FLEXSPI_1PAD, 0x04),

			/* [3] Write Enable (0x06) */
			[4 * 3 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x06,
						      STOP, FLEXSPI_1PAD, 0x00),

			/* [4] Write Status Register for Quad Enable (0x01) */
			[4 * 4 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x01,
						      WRITE_SDR, FLEXSPI_1PAD, 0x01),

			/* [5] Erase Sector 4 KB (0x20, 24-bit addr) */
			[4 * 5 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x20,
						      RADDR_SDR, FLEXSPI_1PAD, 0x18),

			/* [8] Erase Block 64 KB (0xD8, 24-bit addr) */
			[4 * 8 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0xD8,
						      RADDR_SDR, FLEXSPI_1PAD, 0x18),

			/* [9] Quad Input Page Program (0x32, 24-bit addr) */
			[4 * 9 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x32,
						      RADDR_SDR, FLEXSPI_1PAD, 0x18),
			[4 * 9 + 1] = FLEXSPI_LUT_SEQ(WRITE_SDR, FLEXSPI_4PAD, 0x04,
						      STOP, FLEXSPI_1PAD, 0x00),

			/* [11] Chip Erase (0x60) */
			[4 * 11 + 0] = FLEXSPI_LUT_SEQ(CMD_SDR, FLEXSPI_1PAD, 0x60,
						       STOP, FLEXSPI_1PAD, 0x00),
		},
	},
	.page_size = 256u,
	.sector_size = 4u * 1024u,
	.ipcmd_serial_clk_freq = 0x1,
	.block_size = 64u * 1024u,
	.is_uniform_block_size = false,
};

#endif /* CONFIG_NXP_IMXRT_BOOT_HEADER && CONFIG_BOOT_FLEXSPI_NOR */
