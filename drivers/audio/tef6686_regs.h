/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_TEF6686_REGS_H_
#define MARINE_STEREO_TEF6686_REGS_H_

#define TEF6686_CMD_TUNE     0x00U /* [0x00, freq_10khz_hi, freq_10khz_lo] */
#define TEF6686_CMD_SEEK     0x01U /* [0x01, dir (1=up, 0=down)] */
#define TEF6686_REG_STATUS   0x10U /* 4 bytes: [freq_hi, freq_lo, rssi, flags] */
#define TEF6686_REG_RDS_PS   0x20U /* 9 bytes: NUL-terminated 8-char PS */
#define TEF6686_REG_RDS_RT   0x30U /* 65 bytes: NUL-terminated 64-char RT */

#define TEF6686_STATUS_STEREO  BIT(0)

#endif /* MARINE_STEREO_TEF6686_REGS_H_ */
