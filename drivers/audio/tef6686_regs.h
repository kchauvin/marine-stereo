/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * NXP TEF6686HN/V205 (Lithio) binary I2C RPC protocol definitions.
 * Verified against NXP TEF668x User Manual (UM10891 / Lithio Rev 1.x).
 *
 * Command frame format (big-endian):
 *   Write: [module, cmd, index, param0_hi, param0_lo, ...]
 *   Read:  I2C write [module, cmd, index], then I2C read 2*N bytes (big-endian u16 words)
 *
 * NOTE: Cold-booting bare TEF6686HN/V205 silicon from Boot state (op_status == 0)
 * requires uploading NXP's licensed Lithio patch binary blob before entering Idle/Active.
 */

#ifndef MARINE_STEREO_TEF6686_REGS_H_
#define MARINE_STEREO_TEF6686_REGS_H_

#include <zephyr/sys/util.h>

/* Lithio Module IDs */
#define TEF6686_MOD_FM              32U /* 0x20 */
#define TEF6686_MOD_AM              33U /* 0x21 */
#define TEF6686_MOD_AUDIO           48U /* 0x30 */
#define TEF6686_MOD_APPL            64U /* 0x40 */

/* APPL module commands (0x40) */
#define TEF6686_APPL_SET_OP_MODE    1U
#define TEF6686_APPL_GET_OP_STATUS  128U

#define TEF6686_OP_BOOT             0U
#define TEF6686_OP_IDLE             1U
#define TEF6686_OP_ACTIVE           2U

/* FM module commands (0x20) */
#define TEF6686_FM_TUNE_TO          1U   /* params: mode, freq_10khz */
#define TEF6686_FM_SET_RDS          81U  /* params: mode, restart, interface */
#define TEF6686_FM_GET_QUALITY      128U /* returns: status, level, usn, wam, offset, bw, mod */
#define TEF6686_FM_GET_RDS_STATUS   130U /* returns: status, A, B, C, D, err */
#define TEF6686_FM_GET_RDS_DATA     131U /* returns: status, A, B, C, D, err */

/* FM Tune_To modes */
#define TEF6686_TUNE_MODE_STAND_BY  0U
#define TEF6686_TUNE_MODE_PRESET    1U
#define TEF6686_TUNE_MODE_SEARCH    4U

/* FM Set_RDS modes */
#define TEF6686_RDS_MODE_OFF        0U
#define TEF6686_RDS_MODE_DECODER    1U

/* Quality status flags */
#define TEF6686_QUAL_AF_UPDATE      BIT(15)
#define TEF6686_QUAL_STEREO         BIT(15) /* In 'mod' word bit 15 */

/* RDS status word flags */
#define TEF6686_RDS_DATA_AVAIL      BIT(15)
#define TEF6686_RDS_DATA_LOSS       BIT(14)
#define TEF6686_RDS_GROUP_TYPE_B    BIT(11)
#define TEF6686_RDS_SYNC            BIT(9)

/* AUDIO module commands (0x30) */
#define TEF6686_AUDIO_SET_VOLUME    10U
#define TEF6686_AUDIO_SET_MUTE      11U
#define TEF6686_AUDIO_SET_OUT_SRC   13U

#endif /* MARINE_STEREO_TEF6686_REGS_H_ */
