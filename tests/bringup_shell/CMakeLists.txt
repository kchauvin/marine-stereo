# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0

cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(bringup_shell_tests)

target_sources(app PRIVATE
	src/test_bringup_shell.c
	${CMAKE_CURRENT_SOURCE_DIR}/../../app/src/stereo_core.c
	${CMAKE_CURRENT_SOURCE_DIR}/../../app/src/hw_monitor.c
	${CMAKE_CURRENT_SOURCE_DIR}/../../app/src/bringup_shell.c
)
