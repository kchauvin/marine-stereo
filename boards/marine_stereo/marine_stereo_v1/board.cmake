# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0

if(CONFIG_SOC_MIMXRT1176_CM7 OR CONFIG_SECOND_CORE_MCUX)
  board_runner_args(pyocd "--target=mimxrt1170_cm7")
  board_runner_args(jlink "--device=MIMXRT1176xxxA_M7")
  board_runner_args(jlink "--reset")
elseif(CONFIG_SOC_MIMXRT1176_CM4)
  board_runner_args(pyocd "--target=mimxrt1170_cm4")
  board_runner_args(jlink "--device=MIMXRT1176xxxA_M4")
endif()

include("${ZEPHYR_BASE}/boards/common/jlink.board.cmake")
include("${ZEPHYR_BASE}/boards/common/pyocd.board.cmake")
