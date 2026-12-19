/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Register definitions for TI TAS6424-Q1 / TAS6584-Q1 4-channel Class-D amplifiers.
 * Base page (Book 0, Page 0) registers verified against TI TAS6424 / Linux
 * sound/soc/codecs/tas6424.h and TI TAS6584-Q1 app notes (SLOA323/SLOA325).
 *
 * NOTE: Full TAS6584-Q1 DSP / Class-H / real-time load-current-sense coefficients
 * (Books 78/79 etc.) are gated under TI Confidential / NDA restrictions and are
 * generated via TI PurePath Console 3 (PPC3).
 */

#ifndef MARINE_STEREO_TAS6584_REGS_H_
#define MARINE_STEREO_TAS6584_REGS_H_

#include <zephyr/sys/util.h>

/* Page 0 Base Control Registers */
#define TAS6584_REG_MODE_CTRL       0x00U
#define TAS6584_REG_MISC_CTRL1      0x01U
#define TAS6584_REG_MISC_CTRL2      0x02U
#define TAS6584_REG_SAP_CTRL        0x03U
#define TAS6584_REG_CH_STATE_CTRL   0x04U
#define TAS6584_REG_CH1_VOL_CTRL    0x05U
#define TAS6584_REG_CH2_VOL_CTRL    0x06U
#define TAS6584_REG_CH3_VOL_CTRL    0x07U
#define TAS6584_REG_CH4_VOL_CTRL    0x08U
#define TAS6584_REG_DC_DIAG_CTRL1   0x09U
#define TAS6584_REG_DC_DIAG_CTRL2   0x0AU
#define TAS6584_REG_DC_DIAG_CTRL3   0x0BU
#define TAS6584_REG_DC_REP12        0x0CU
#define TAS6584_REG_DC_REP34        0x0DU
#define TAS6584_REG_CHANNEL_STATE   0x0FU
#define TAS6584_REG_CHANNEL_FAULT   0x10U
#define TAS6584_REG_GLOB_FAULT1     0x11U
#define TAS6584_REG_GLOB_FAULT2     0x12U
#define TAS6584_REG_WARN            0x13U
#define TAS6584_REG_PIN_CTRL        0x14U
#define TAS6584_REG_MISC_CTRL3      0x21U
#define TAS6584_REG_CLIP_CTRL       0x22U
#define TAS6584_REG_CLIP_WARN       0x24U
#define TAS6584_REG_MISC_CTRL4      0x26U

/* TAS6584_REG_MODE_CTRL (0x00) */
#define TAS6584_MODE_RESET          BIT(7)

/* TAS6584_REG_SAP_CTRL (0x03) */
#define TAS6584_SAP_RATE_44100      (0x00U << 6)
#define TAS6584_SAP_RATE_48000      (0x01U << 6)
#define TAS6584_SAP_RATE_96000      (0x02U << 6)
#define TAS6584_SAP_FMT_I2S         0x04U
#define TAS6584_SAP_FMT_LEFTJ       0x05U
#define TAS6584_SAP_FMT_DSP_TDM     0x06U

/* TAS6584_REG_CH_STATE_CTRL (0x04) — 2 bits per channel */
#define TAS6584_CH_STATE_PLAY       0x00U
#define TAS6584_CH_STATE_HIZ        0x01U
#define TAS6584_CH_STATE_MUTE       0x02U
#define TAS6584_CH_STATE_DIAG       0x03U

#define TAS6584_ALL_STATE_PLAY      0x00U
#define TAS6584_ALL_STATE_HIZ       0x55U
#define TAS6584_ALL_STATE_MUTE      0xAAU
#define TAS6584_ALL_STATE_DIAG      0xFFU

/* TAS6584_REG_CHANNEL_FAULT (0x10) */
#define TAS6584_CHFAULT_OC_MASK     0xF0U
#define TAS6584_CHFAULT_DC_MASK     0x0FU

/* TAS6584_REG_GLOB_FAULT1 (0x11) */
#define TAS6584_GFAULT1_CLOCK       BIT(4)
#define TAS6584_GFAULT1_PVDD_OV     BIT(3)
#define TAS6584_GFAULT1_VBAT_OV     BIT(2)
#define TAS6584_GFAULT1_PVDD_UV     BIT(1)
#define TAS6584_GFAULT1_VBAT_UV     BIT(0)

/* TAS6584_REG_GLOB_FAULT2 (0x12) */
#define TAS6584_GFAULT2_OTSD        BIT(4)
#define TAS6584_GFAULT2_OTSD_CH_MASK 0x0FU

/* TAS6584_REG_WARN (0x13) */
#define TAS6584_WARN_OTW_MASK       0x1FU

/* TAS6584_REG_MISC_CTRL3 (0x21) */
#define TAS6584_MISC3_CLEAR_FAULT   BIT(7)

/* Digital volume scaling: 0x00 = mute (-100 dB), 0xCF = 0 dB (0.5 dB/step) */
#define TAS6584_VOL_0DB_REG         0xCFU

#endif /* MARINE_STEREO_TAS6584_REGS_H_ */
