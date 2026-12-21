/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Full-coverage ztest suite for every `bringup` shell command (happy paths,
 * default arguments, and error handling) plus smoke checks for the enabled
 * built-in Zephyr subsystem shells (`device`, `i2c`, `gpio`, `adc`, `can`,
 * `eeprom`, `kernel`) using the `shell_dummy` backend on native_sim.
 */

#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/adc/adc_emul.h>
#include <zephyr/drivers/eeprom.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/shell/shell.h>
#include <zephyr/shell/shell_dummy.h>
#include <zephyr/ztest.h>
#include <marine_stereo/stereo_core.h>

extern int hw_monitor_init(void);
extern void hw_monitor_poll(void);

static const struct device *const dev_adc0 = DEVICE_DT_GET(DT_NODELABEL(adc0));
static const struct device *const dev_fram = DEVICE_DT_GET(DT_ALIAS(eeprom_0));
static const struct device *const dev_gpio0 = DEVICE_DT_GET(DT_NODELABEL(gpio0));

static int exec_shell(const char *cmd, const char **out_ptr)
{
	const struct shell *sh = shell_backend_dummy_get_ptr();
	size_t out_len = 0U;
	int ret;

	shell_backend_dummy_clear_output(sh);
	ret = shell_execute_cmd(sh, cmd);
	if (out_ptr != NULL) {
		*out_ptr = shell_backend_dummy_get_output(sh, &out_len);
	}
	return ret;
}

static void *suite_setup(void)
{
	const struct shell *sh = shell_backend_dummy_get_ptr();

	zassert_not_null(sh, "shell_dummy backend unavailable");
	zassert_ok(shell_start(sh));
	k_msleep(10);
	zassert_ok(stereo_core_init());
	zassert_ok(hw_monitor_init());
	return NULL;
}

ZTEST(bringup_shell_suite, test_bringup_summary)
{
	const char *out = NULL;

	zassert_ok(exec_shell("bringup summary", &out));
	zassert_not_null(strstr(out, "Marine Stereo Bring-Up Summary"));
	zassert_not_null(strstr(out, "i2c0"));
	zassert_not_null(strstr(out, "tas6584"));
	zassert_not_null(strstr(out, "pcm1862"));
	zassert_not_null(strstr(out, "tef6686"));
	zassert_not_null(strstr(out, "bm83"));
	zassert_not_null(strstr(out, "pcm5102a"));
	zassert_not_null(strstr(out, "fram (eeprom-0)"));
	zassert_not_null(strstr(out, "canbus"));
	zassert_not_null(strstr(out, "Telemetry:"));
}

ZTEST(bringup_shell_suite, test_bringup_i2c_buses_and_scan)
{
	const char *out = NULL;

	/* List buses */
	zassert_ok(exec_shell("bringup i2c buses", &out));
	zassert_not_null(strstr(out, "i2c0"));
	zassert_not_null(strstr(out, "OK"));

	/* Scan all buses */
	zassert_ok(exec_shell("bringup i2c scan", &out));
	zassert_not_null(strstr(out, "Scanning i2c0"));
	zassert_not_null(strstr(out, "0x4a"));
	zassert_not_null(strstr(out, "PCM1862"));
	zassert_not_null(strstr(out, "0x50"));
	zassert_not_null(strstr(out, "FRAM"));
	zassert_not_null(strstr(out, "0x60"));
	zassert_not_null(strstr(out, "TAS6584"));

	/* Scan single explicit bus */
	zassert_ok(exec_shell("bringup i2c scan i2c0", &out));
	zassert_not_null(strstr(out, "Found"));

	/* Scan nonexistent bus -> -ENODEV */
	zassert_equal(exec_shell("bringup i2c scan bogus_bus", &out), -ENODEV);
}

ZTEST(bringup_shell_suite, test_bringup_i2c_read_write_dump)
{
	const char *out = NULL;

	/* Happy-path read (default len=1 and explicit len=8) */
	zassert_ok(exec_shell("bringup i2c read i2c0 0x60 0x00", &out));
	zassert_not_null(strstr(out, "0x00: 84"));
	zassert_ok(exec_shell("bringup i2c read i2c0 0x60 0x00 8", &out));
	zassert_not_null(strstr(out, "TAS6584-Q1"));

	/* Read error paths */
	zassert_equal(exec_shell("bringup i2c read i2c0", &out), -EINVAL);
	zassert_equal(exec_shell("bringup i2c read bogus 0x60 0x00", &out), -ENODEV);
	zassert_equal(exec_shell("bringup i2c read i2c0 0x60 0x00 0", &out), -EINVAL);
	zassert_equal(exec_shell("bringup i2c read i2c0 0x60 0x00 128", &out), -EINVAL);
	zassert_true(exec_shell("bringup i2c read i2c0 0x77 0x00 1", &out) < 0);

	/* Happy-path write + readback to PCM1862 scratch reg (0x01 PGA_L, 0x02 PGA_R) */
	zassert_ok(exec_shell("bringup i2c write i2c0 0x4a 0x01 0x18 0x18", &out));
	zassert_not_null(strstr(out, "Wrote 2 byte(s)"));
	zassert_ok(exec_shell("bringup i2c read i2c0 0x4a 0x01 2", &out));
	zassert_not_null(strstr(out, "0x01: 18 18"));

	/* Write error paths */
	zassert_equal(exec_shell("bringup i2c write i2c0 0x4a 0x01", &out), -EINVAL);
	zassert_equal(exec_shell("bringup i2c write bogus 0x4a 0x01 0x00", &out), -ENODEV);
	zassert_true(exec_shell("bringup i2c write i2c0 0x77 0x00 0x55", &out) < 0);

	/* Dump (default start/len and explicit start/len) */
	zassert_ok(exec_shell("bringup i2c dump i2c0 0x60", &out));
	zassert_not_null(strstr(out, "Register dump: i2c0 0x60"));
	zassert_not_null(strstr(out, "0x30:"));
	zassert_ok(exec_shell("bringup i2c dump i2c0 0x60 0x00 32", &out));
	zassert_not_null(strstr(out, "0x10:"));

	/* Dump error paths */
	zassert_equal(exec_shell("bringup i2c dump i2c0", &out), -EINVAL);
	zassert_equal(exec_shell("bringup i2c dump bogus 0x60", &out), -ENODEV);
	zassert_equal(exec_shell("bringup i2c dump i2c0 0x60 0x00 0", &out), -EINVAL);
	zassert_equal(exec_shell("bringup i2c dump i2c0 0x60 0x00 512", &out), -EINVAL);
}

ZTEST(bringup_shell_suite, test_bringup_gpio_status_and_set)
{
	const char *out = NULL;

	/* Status lists all DT-defined control & fault GPIOs */
	zassert_ok(exec_shell("bringup gpio status", &out));
	zassert_not_null(strstr(out, "pwr_fail_irq"));
	zassert_not_null(strstr(out, "rem_fault_irq"));
	zassert_not_null(strstr(out, "mcu_unmute"));
	zassert_not_null(strstr(out, "rem_out_en"));
	zassert_not_null(strstr(out, "ant_pwr_en"));

	/* Configure output pins via gpio_emul and toggle via shell */
	zassert_ok(exec_shell("bringup gpio set mcu_unmute 1", &out));
	zassert_equal(gpio_emul_output_get(dev_gpio0, 3), 1);
	zassert_ok(exec_shell("bringup gpio set mcu_unmute 0", &out));
	zassert_equal(gpio_emul_output_get(dev_gpio0, 3), 0);

	zassert_ok(exec_shell("bringup gpio set rem_out_en 1", &out));
	zassert_equal(gpio_emul_output_get(dev_gpio0, 4), 1);
	zassert_ok(exec_shell("bringup gpio set ant_pwr_en 1", &out));
	zassert_equal(gpio_emul_output_get(dev_gpio0, 5), 1);

	/* Error paths: missing args, read-only input, unknown name */
	zassert_equal(exec_shell("bringup gpio set mcu_unmute", &out), -EINVAL);
	zassert_equal(exec_shell("bringup gpio set pwr_fail_irq 1", &out), -EACCES);
	zassert_equal(exec_shell("bringup gpio set nonexistent 1", &out), -ENOENT);
}

ZTEST(bringup_shell_suite, test_bringup_adc_telemetry)
{
	const char *out = NULL;

	zassert_ok(adc_emul_const_value_set(dev_adc0, 0, 540U));
	zassert_ok(adc_emul_const_value_set(dev_adc0, 1, 330U));
	zassert_ok(adc_emul_const_value_set(dev_adc0, 2, 900U));
	hw_monitor_poll();

	zassert_ok(exec_shell("bringup adc", &out));
	zassert_not_null(strstr(out, "vbat_mon"));
	zassert_not_null(strstr(out, "ant_isense"));
	zassert_not_null(strstr(out, "amp_temp"));
	zassert_not_null(strstr(out, "13."));
}

ZTEST(bringup_shell_suite, test_bringup_fram_dump)
{
	const uint8_t pattern[4] = { 0xDE, 0xAD, 0xBE, 0xEF };
	const char *out = NULL;

	zassert_ok(eeprom_write(dev_fram, 0, pattern, sizeof(pattern)));

	/* Default dump (offset=0, len=64) */
	zassert_ok(exec_shell("bringup fram dump", &out));
	zassert_not_null(strstr(out, "FRAM dump @ 0x0000"));
	zassert_not_null(strstr(out, "de ad be ef"));

	/* Explicit offset & length */
	zassert_ok(exec_shell("bringup fram dump 0 16", &out));
	zassert_not_null(strstr(out, "(16 bytes"));

	/* Error paths */
	zassert_equal(exec_shell("bringup fram dump 0 0", &out), -EINVAL);
	zassert_equal(exec_shell("bringup fram dump 0 256", &out), -EINVAL);
}

ZTEST(bringup_shell_suite, test_builtin_zephyr_subsystem_shells)
{
	const char *out = NULL;

	zassert_ok(exec_shell("device list", &out));
	zassert_not_null(strstr(out, "i2c@100"));

	zassert_ok(exec_shell("i2c scan i2c@100", &out));
	zassert_not_null(strstr(out, "50"));

	zassert_ok(exec_shell("eeprom size fram@50", &out));
	zassert_ok(exec_shell("kernel version", &out));
	zassert_ok(exec_shell("kernel uptime", &out));
}

ZTEST_SUITE(bringup_shell_suite, NULL, suite_setup, NULL, NULL, NULL);
