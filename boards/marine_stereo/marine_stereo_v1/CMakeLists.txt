# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0

if(CONFIG_NXP_IMXRT_BOOT_HEADER)
  zephyr_library()
  if(NOT ((DEFINED CONFIG_BOARD_MARINE_STEREO_V1_MIMXRT1176_CM7)
    OR (DEFINED CONFIG_BOARD_MARINE_STEREO_V1_MIMXRT1176_CM4)))
    message(WARNING "Targeting marine_stereo_v1 with an unrecognized core config")
  endif()
  if(CONFIG_BOOT_FLEXSPI_NOR)
    # Flash configuration block (FCFB) for ISSI IS25LP128F-JBLE 16 MB QSPI NOR
    zephyr_compile_definitions(XIP_BOOT_HEADER_ENABLE=1)
    zephyr_compile_definitions(BOARD_FLASH_SIZE=CONFIG_FLASH_SIZE*1024)
    zephyr_library_sources(xip/marine_stereo_v1_flexspi_nor_config.c)
    zephyr_library_include_directories(xip)
  endif()
endif()
