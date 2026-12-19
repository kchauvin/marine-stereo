/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Register definitions for Texas Instruments PCM1862 2-channel 192 kHz audio ADC.
 * Verified against TI PCM186x datasheet (SLAS831) & Linux sound/soc/codecs/pcm186x.h.
 */

#ifndef MARINE_STEREO_PCM1862_REGS_H_
#define MARINE_STEREO_PCM1862_REGS_H_

#include <zephyr/sys/util.h>

/* Page select register (common across all pages) */
#define PCM1862_REG_PAGE            0x00U
#define PCM1862_PAGE_RESET_VAL      0xFEU

/* Page 0 registers */
#define PCM1862_REG_PGA_VAL_CH1_L   0x01U /* 0.5 dB/step, signed two's complement */
#define PCM1862_REG_PGA_VAL_CH1_R   0x02U
#define PCM1862_REG_PGA_CTRL        0x05U /* Bit 7: Smooth, Bit 6: Zero-cross, Bit 0: Disable */
#define PCM1862_REG_ADC1_INPUT_SEL_L 0x06U
#define PCM1862_REG_ADC1_INPUT_SEL_R 0x07U
#define PCM1862_REG_PCM_CFG         0x0BU /* Audio interface format & word length */
#define PCM1862_REG_TDM_TX_SEL      0x0CU
#define PCM1862_REG_CLK_CTRL        0x20U /* Clock source & master/slave select */
#define PCM1862_REG_PLL_CTRL        0x28U
#define PCM1862_REG_INT_ENABLE      0x60U
#define PCM1862_REG_INT_FLAG        0x61U
#define PCM1862_REG_POWER_CTRL      0x70U
#define PCM1862_REG_FILTER_MUTE_CTRL 0x71U
#define PCM1862_REG_DEVICE_STATUS   0x72U
#define PCM1862_REG_FSAMPLE_STATUS  0x73U
#define PCM1862_REG_DIV_STATUS      0x74U
#define PCM1862_REG_CLK_STATUS      0x75U
#define PCM1862_REG_SUPPLY_STATUS   0x78U

/* PCM1862_REG_PGA_CTRL (0x05) */
#define PCM1862_PGA_CTRL_SMOOTH     BIT(7)
#define PCM1862_PGA_CTRL_ZC         BIT(6)

/* PCM1862_REG_ADC1_INPUT_SEL_L/R (0x06 / 0x07) */
#define PCM1862_INPUT_POL_INV       BIT(7)
#define PCM1862_INPUT_SE_VIN1       0x01U /* Single-ended VINL1/VINR1 */
#define PCM1862_INPUT_SE_VIN2       0x02U /* Single-ended VINL2/VINR2 */
#define PCM1862_INPUT_SE_VIN3       0x04U
#define PCM1862_INPUT_SE_VIN4       0x08U
#define PCM1862_INPUT_DIFF_VIN1_2   0x10U

/* PCM1862_REG_PCM_CFG (0x0B) */
#define PCM1862_PCM_CFG_RX_WLEN_24  (0x01U << 6)
#define PCM1862_PCM_CFG_TX_WLEN_32  (0x00U << 2)
#define PCM1862_PCM_CFG_TX_WLEN_24  (0x01U << 2)
#define PCM1862_PCM_CFG_TX_WLEN_20  (0x02U << 2)
#define PCM1862_PCM_CFG_TX_WLEN_16  (0x03U << 2)
#define PCM1862_PCM_CFG_FMT_I2S     0x00U
#define PCM1862_PCM_CFG_FMT_LEFTJ   0x01U
#define PCM1862_PCM_CFG_FMT_RIGHTJ  0x02U
#define PCM1862_PCM_CFG_FMT_TDM     0x03U

/* PCM1862_REG_CLK_CTRL (0x20) */
#define PCM1862_CLK_CTRL_MST_MODE   BIT(4)
#define PCM1862_CLK_CTRL_CLKDET_EN  BIT(0)

/* PCM1862_REG_POWER_CTRL (0x70) */
#define PCM1862_PWR_CTRL_PWRDN      BIT(2)
#define PCM1862_PWR_CTRL_SLEEP      BIT(1)
#define PCM1862_PWR_CTRL_STBY       BIT(0)

/* PCM1862_REG_FILTER_MUTE_CTRL (0x71) */
#define PCM1862_MUTE_CH1_L          BIT(0)
#define PCM1862_MUTE_CH1_R          BIT(1)
#define PCM1862_MUTE_CH1_ALL        (PCM1862_MUTE_CH1_L | PCM1862_MUTE_CH1_R)

/* PCM1862_REG_SUPPLY_STATUS (0x78) */
#define PCM1862_SUPPLY_DVDD         BIT(2)
#define PCM1862_SUPPLY_AVDD         BIT(1)
#define PCM1862_SUPPLY_LDO          BIT(0)

#endif /* MARINE_STEREO_PCM1862_REGS_H_ */
