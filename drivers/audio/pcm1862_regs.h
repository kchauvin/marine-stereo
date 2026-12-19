/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_PCM1862_REGS_H_
#define MARINE_STEREO_PCM1862_REGS_H_

#define PCM1862_REG_PAGE       0x00U
#define PCM1862_REG_PGA_L      0x01U /* 0.5 dB/step signed (-12..+32 dB => -24..+64) */
#define PCM1862_REG_PGA_R      0x02U
#define PCM1862_REG_ADC_CTRL   0x71U
#define PCM1862_ADC_MUTE_MASK  0x03U

#endif /* MARINE_STEREO_PCM1862_REGS_H_ */
