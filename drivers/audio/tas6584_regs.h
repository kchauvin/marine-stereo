/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 */

#ifndef MARINE_STEREO_TAS6584_REGS_H_
#define MARINE_STEREO_TAS6584_REGS_H_

#define TAS6584_REG_DEVICE_ID     0x00U
#define TAS6584_DEVICE_ID_VAL     0x84U
#define TAS6584_REG_POWER_CTRL    0x03U
#define TAS6584_POWER_PLAY        BIT(0)
#define TAS6584_REG_VOL_ZONE1     0x04U
#define TAS6584_REG_VOL_ZONE2     0x05U
#define TAS6584_REG_MUTE          0x06U
#define TAS6584_MUTE_ALL_MASK     0x0FU
#define TAS6584_REG_FAULT_STATUS  0x70U

#endif /* MARINE_STEREO_TAS6584_REGS_H_ */
