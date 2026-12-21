/*
 * Copyright 2026 Open Marine Stereo Project
 * SPDX-License-Identifier: Apache-2.0
 *
 * Friendly hardware bring-up & debug shell (`bringup ...`).
 * Discovers buses and GPIOs from devicetree so the exact same commands work on
 * both marine_stereo_v1/mimxrt1176/cm7 hardware and native_sim emulators.
 */

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/drivers/eeprom.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/shell/shell.h>
#include <marine_stereo/stereo_core.h>

#define BRINGUP_MAX_I2C_LEN   64U
#define BRINGUP_MAX_DUMP_LEN  256U

struct bus_entry {
	const char *label;
	const struct device *dev;
};

static const struct bus_entry *get_i2c_buses(size_t *count)
{
	static const struct bus_entry buses[] = {
#if DT_NODE_HAS_STATUS(DT_NODELABEL(lpi2c1), okay)
		{ "lpi2c1", DEVICE_DT_GET(DT_NODELABEL(lpi2c1)) },
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(lpi2c2), okay)
		{ "lpi2c2", DEVICE_DT_GET(DT_NODELABEL(lpi2c2)) },
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(lpi2c3), okay)
		{ "lpi2c3", DEVICE_DT_GET(DT_NODELABEL(lpi2c3)) },
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(i2c0), okay)
		{ "i2c0", DEVICE_DT_GET(DT_NODELABEL(i2c0)) },
#endif
	};

	*count = ARRAY_SIZE(buses);
	return buses;
}

static const struct device *find_i2c_bus(const char *name)
{
	size_t n = 0U;
	const struct bus_entry *buses = get_i2c_buses(&n);

	for (size_t i = 0; i < n; i++) {
		if (strcmp(buses[i].label, name) == 0 ||
		    (buses[i].dev != NULL && strcmp(buses[i].dev->name, name) == 0)) {
			return buses[i].dev;
		}
	}
	return device_get_binding(name);
}

static const char *identify_i2c_addr(uint8_t addr)
{
#if DT_NODE_HAS_STATUS(DT_NODELABEL(fram0), okay)
	if (addr == DT_REG_ADDR(DT_NODELABEL(fram0))) {
		return "FRAM (eeprom-0)";
	}
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(tas6584), okay)
	if (addr == DT_REG_ADDR(DT_NODELABEL(tas6584))) {
		return "TAS6584-Q1 Class-D Amp";
	}
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(pcm1862), okay)
	if (addr == DT_REG_ADDR(DT_NODELABEL(pcm1862))) {
		return "PCM1862 Aux ADC";
	}
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(tef6686), okay)
	if (addr == DT_REG_ADDR(DT_NODELABEL(tef6686))) {
		return "TEF6686 FM+RDS Tuner";
	}
#endif
	return "unknown";
}

static void print_hex_dump(const struct shell *sh, uint32_t base_addr,
			   const uint8_t *buf, size_t len)
{
	for (size_t off = 0; off < len; off += 16U) {
		char line[96];
		int pos = snprintk(line, sizeof(line), "0x%02x:", (unsigned int)(base_addr + off));
		size_t row = MIN(16U, len - off);

		for (size_t i = 0; i < 16U; i++) {
			if (i < row) {
				pos += snprintk(line + pos, sizeof(line) - pos, " %02x",
						buf[off + i]);
			} else {
				pos += snprintk(line + pos, sizeof(line) - pos, "   ");
			}
		}
		pos += snprintk(line + pos, sizeof(line) - pos, "  |");
		for (size_t i = 0; i < row; i++) {
			uint8_t c = buf[off + i];

			pos += snprintk(line + pos, sizeof(line) - pos, "%c",
					(c >= 0x20U && c < 0x7FU) ? (char)c : '.');
		}
		snprintk(line + pos, sizeof(line) - pos, "|");
		shell_print(sh, "%s", line);
	}
}

static void print_dev_ready(const struct shell *sh, const char *label,
			    const struct device *dev)
{
	if (dev == NULL) {
		shell_print(sh, "  %-18s : MISSING", label);
		return;
	}
	shell_print(sh, "  %-18s : %-5s (%s)", label,
		    device_is_ready(dev) ? "OK" : "FAIL", dev->name);
}

static int cmd_bringup_summary(const struct shell *sh, size_t argc, char **argv)
{
	struct stereo_state st;
	size_t bus_count = 0U;
	const struct bus_entry *buses = get_i2c_buses(&bus_count);

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	shell_print(sh, "=== Marine Stereo Bring-Up Summary (%s) ===", CONFIG_BOARD);
	shell_print(sh, "I2C Buses:");
	for (size_t i = 0; i < bus_count; i++) {
		print_dev_ready(sh, buses[i].label, buses[i].dev);
	}
	shell_print(sh, "Peripherals:");
#if DT_NODE_HAS_STATUS(DT_NODELABEL(tas6584), okay)
	print_dev_ready(sh, "tas6584", DEVICE_DT_GET(DT_NODELABEL(tas6584)));
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(pcm1862), okay)
	print_dev_ready(sh, "pcm1862", DEVICE_DT_GET(DT_NODELABEL(pcm1862)));
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(tef6686), okay)
	print_dev_ready(sh, "tef6686", DEVICE_DT_GET(DT_NODELABEL(tef6686)));
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(bm83), okay)
	print_dev_ready(sh, "bm83", DEVICE_DT_GET(DT_NODELABEL(bm83)));
#endif
#if DT_NODE_HAS_STATUS(DT_NODELABEL(pcm5102a_dac), okay)
	print_dev_ready(sh, "pcm5102a", DEVICE_DT_GET(DT_NODELABEL(pcm5102a_dac)));
#endif
#if DT_NODE_EXISTS(DT_ALIAS(eeprom_0)) && DT_NODE_HAS_STATUS(DT_ALIAS(eeprom_0), okay)
	print_dev_ready(sh, "fram (eeprom-0)", DEVICE_DT_GET(DT_ALIAS(eeprom_0)));
#endif
#if DT_NODE_EXISTS(DT_CHOSEN(zephyr_canbus)) && DT_NODE_HAS_STATUS(DT_CHOSEN(zephyr_canbus), okay)
	print_dev_ready(sh, "canbus", DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus)));
#endif

	stereo_core_get_state(&st);
	shell_print(sh, "Telemetry: VBAT=%u.%02u V | ANT=%u mA | TEMP=%d.%d C | HW_MUTE=%d | AMP_FAULT=0x%02x",
		    st.vbat_mv / 1000U, (st.vbat_mv % 1000U) / 10U,
		    st.ant_ma,
		    st.amp_temp_dc / 10, abs(st.amp_temp_dc % 10),
		    st.hw_mute_active ? 1 : 0,
		    st.amp_fault_mask);
	return 0;
}

static int cmd_i2c_buses(const struct shell *sh, size_t argc, char **argv)
{
	size_t n = 0U;
	const struct bus_entry *buses = get_i2c_buses(&n);

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	for (size_t i = 0; i < n; i++) {
		print_dev_ready(sh, buses[i].label, buses[i].dev);
	}
	return 0;
}

static int scan_one_bus(const struct shell *sh, const char *label,
			const struct device *bus)
{
	int found = 0;

	if (bus == NULL || !device_is_ready(bus)) {
		shell_error(sh, "I2C bus '%s' not ready", label);
		return -ENODEV;
	}

	shell_print(sh, "Scanning %s (%s)...", label, bus->name);
	for (uint8_t addr = 0x08U; addr <= 0x77U; addr++) {
		uint8_t dummy = 0U;
		struct i2c_msg msg = {
			.buf = &dummy,
			.len = 0U,
			.flags = I2C_MSG_WRITE | I2C_MSG_STOP,
		};

		/* Prefer 1-byte read probe (matches Zephyr i2c scan for LPI2C & emulators) */
		if (i2c_read(bus, &dummy, 1U, addr) == 0 ||
		    i2c_transfer(bus, &msg, 1, addr) == 0) {
			shell_print(sh, "  0x%02x  %s", addr, identify_i2c_addr(addr));
			found++;
		}
	}
	if (found == 0) {
		shell_print(sh, "  (no devices responded)");
	} else {
		shell_print(sh, "Found %d device(s) on %s.", found, label);
	}
	return 0;
}

static int cmd_i2c_scan(const struct shell *sh, size_t argc, char **argv)
{
	if (argc >= 2) {
		const struct device *bus = find_i2c_bus(argv[1]);

		return scan_one_bus(sh, argv[1], bus);
	}

	size_t n = 0U;
	const struct bus_entry *buses = get_i2c_buses(&n);

	for (size_t i = 0; i < n; i++) {
		(void)scan_one_bus(sh, buses[i].label, buses[i].dev);
	}
	return 0;
}

static int cmd_i2c_read(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t buf[BRINGUP_MAX_I2C_LEN];

	if (argc < 4) {
		shell_error(sh, "Usage: bringup i2c read <bus> <addr> <reg> [len=1]");
		return -EINVAL;
	}

	const struct device *bus = find_i2c_bus(argv[1]);

	if (bus == NULL || !device_is_ready(bus)) {
		shell_error(sh, "I2C bus '%s' not ready", argv[1]);
		return -ENODEV;
	}

	uint16_t addr = (uint16_t)strtoul(argv[2], NULL, 0);
	uint8_t reg = (uint8_t)strtoul(argv[3], NULL, 0);
	size_t len = (argc >= 5) ? (size_t)strtoul(argv[4], NULL, 0) : 1U;

	if (len == 0U || len > sizeof(buf)) {
		shell_error(sh, "len must be 1..%u", (unsigned int)sizeof(buf));
		return -EINVAL;
	}

	int ret = i2c_write_read(bus, addr, &reg, 1U, buf, len);

	if (ret < 0) {
		shell_error(sh, "I2C read %s 0x%02x reg 0x%02x failed: %d",
			    argv[1], addr, reg, ret);
		return ret;
	}

	shell_print(sh, "%s 0x%02x (%s) reg 0x%02x [%u]:",
		    argv[1], addr, identify_i2c_addr((uint8_t)addr), reg, (unsigned int)len);
	print_hex_dump(sh, reg, buf, len);
	return 0;
}

static int cmd_i2c_write(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t tx[1 + BRINGUP_MAX_I2C_LEN];

	if (argc < 5) {
		shell_error(sh, "Usage: bringup i2c write <bus> <addr> <reg> <b0> [b1 ...]");
		return -EINVAL;
	}

	const struct device *bus = find_i2c_bus(argv[1]);

	if (bus == NULL || !device_is_ready(bus)) {
		shell_error(sh, "I2C bus '%s' not ready", argv[1]);
		return -ENODEV;
	}

	uint16_t addr = (uint16_t)strtoul(argv[2], NULL, 0);
	uint8_t reg = (uint8_t)strtoul(argv[3], NULL, 0);
	size_t nbytes = argc - 4U;

	if (nbytes > BRINGUP_MAX_I2C_LEN) {
		shell_error(sh, "Too many bytes (max %u)", BRINGUP_MAX_I2C_LEN);
		return -EINVAL;
	}

	tx[0] = reg;
	for (size_t i = 0; i < nbytes; i++) {
		tx[1U + i] = (uint8_t)strtoul(argv[4U + i], NULL, 0);
	}

	int ret = i2c_write(bus, tx, nbytes + 1U, addr);

	if (ret < 0) {
		shell_error(sh, "I2C write %s 0x%02x reg 0x%02x failed: %d",
			    argv[1], addr, reg, ret);
		return ret;
	}

	shell_print(sh, "Wrote %u byte(s) to %s 0x%02x reg 0x%02x.",
		    (unsigned int)nbytes, argv[1], addr, reg);
	return 0;
}

static int cmd_i2c_dump(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t buf[BRINGUP_MAX_DUMP_LEN];

	if (argc < 3) {
		shell_error(sh, "Usage: bringup i2c dump <bus> <addr> [start=0x00] [len=64]");
		return -EINVAL;
	}

	const struct device *bus = find_i2c_bus(argv[1]);

	if (bus == NULL || !device_is_ready(bus)) {
		shell_error(sh, "I2C bus '%s' not ready", argv[1]);
		return -ENODEV;
	}

	uint16_t addr = (uint16_t)strtoul(argv[2], NULL, 0);
	uint8_t start = (argc >= 4) ? (uint8_t)strtoul(argv[3], NULL, 0) : 0x00U;
	size_t len = (argc >= 5) ? (size_t)strtoul(argv[4], NULL, 0) : 64U;

	if (len == 0U || len > sizeof(buf)) {
		shell_error(sh, "len must be 1..%u", (unsigned int)sizeof(buf));
		return -EINVAL;
	}

	int ret = i2c_write_read(bus, addr, &start, 1U, buf, len);

	if (ret < 0) {
		shell_error(sh, "I2C dump failed: %d", ret);
		return ret;
	}

	shell_print(sh, "Register dump: %s 0x%02x (%s)",
		    argv[1], addr, identify_i2c_addr((uint8_t)addr));
	print_hex_dump(sh, start, buf, len);
	return 0;
}

struct named_gpio {
	const char *name;
	struct gpio_dt_spec spec;
	bool is_output;
};

static const struct named_gpio board_gpios[] = {
#if DT_NODE_EXISTS(DT_NODELABEL(pwr_fail_irq))
	{ "pwr_fail_irq", GPIO_DT_SPEC_GET(DT_NODELABEL(pwr_fail_irq), gpios), false },
#endif
#if DT_NODE_EXISTS(DT_NODELABEL(rem_fault_irq))
	{ "rem_fault_irq", GPIO_DT_SPEC_GET(DT_NODELABEL(rem_fault_irq), gpios), false },
#endif
#if DT_NODE_EXISTS(DT_NODELABEL(mcu_unmute))
	{ "mcu_unmute", GPIO_DT_SPEC_GET(DT_NODELABEL(mcu_unmute), gpios), true },
#endif
#if DT_NODE_EXISTS(DT_NODELABEL(rem_out_en))
	{ "rem_out_en", GPIO_DT_SPEC_GET(DT_NODELABEL(rem_out_en), gpios), true },
#endif
#if DT_NODE_EXISTS(DT_NODELABEL(ant_pwr_en))
	{ "ant_pwr_en", GPIO_DT_SPEC_GET(DT_NODELABEL(ant_pwr_en), gpios), true },
#endif
#if DT_NODE_EXISTS(DT_NODELABEL(status_led))
	{ "status_led", GPIO_DT_SPEC_GET(DT_NODELABEL(status_led), gpios), true },
#endif
};

static int cmd_gpio_status(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	for (size_t i = 0; i < ARRAY_SIZE(board_gpios); i++) {
		const struct named_gpio *g = &board_gpios[i];

		if (!gpio_is_ready_dt(&g->spec)) {
			shell_print(sh, "  %-16s : NOT READY", g->name);
			continue;
		}
		int val = gpio_pin_get_dt(&g->spec);

		shell_print(sh, "  %-16s : %d  (%s, %s pin %u)",
			    g->name, val,
			    g->is_output ? "OUT" : "IN ",
			    g->spec.port->name, g->spec.pin);
	}
	return 0;
}

static int cmd_gpio_set(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 3) {
		shell_error(sh, "Usage: bringup gpio set <name> <0|1>");
		return -EINVAL;
	}

	int val = (strtol(argv[2], NULL, 0) != 0) ? 1 : 0;

	for (size_t i = 0; i < ARRAY_SIZE(board_gpios); i++) {
		const struct named_gpio *g = &board_gpios[i];

		if (strcmp(g->name, argv[1]) == 0) {
			if (!g->is_output) {
				shell_error(sh, "'%s' is an input signal", g->name);
				return -EACCES;
			}
			int ret = gpio_pin_set_dt(&g->spec, val);

			shell_print(sh, "%s -> %d (ret=%d)", g->name, val, ret);
			return ret;
		}
	}

	shell_error(sh, "Unknown GPIO '%s' (try: bringup gpio status)", argv[1]);
	return -ENOENT;
}

static int cmd_bringup_adc(const struct shell *sh, size_t argc, char **argv)
{
	struct stereo_state st;

	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	stereo_core_get_state(&st);
	shell_print(sh, "Telemetry Channels (zephyr,user io-channels):");
	shell_print(sh, "  vbat_mon   : %u.%02u V (%u mV)",
		    st.vbat_mv / 1000U, (st.vbat_mv % 1000U) / 10U, st.vbat_mv);
	shell_print(sh, "  ant_isense : %u mA", st.ant_ma);
	shell_print(sh, "  amp_temp   : %d.%d C",
		    st.amp_temp_dc / 10, abs(st.amp_temp_dc % 10));
	return 0;
}

static int cmd_fram_dump(const struct shell *sh, size_t argc, char **argv)
{
#if DT_NODE_EXISTS(DT_ALIAS(eeprom_0)) && DT_NODE_HAS_STATUS(DT_ALIAS(eeprom_0), okay)
	const struct device *fram = DEVICE_DT_GET(DT_ALIAS(eeprom_0));
	uint8_t buf[128];
	off_t off = (argc >= 2) ? (off_t)strtoul(argv[1], NULL, 0) : 0;
	size_t len = (argc >= 3) ? (size_t)strtoul(argv[2], NULL, 0) : 64U;

	if (!device_is_ready(fram)) {
		shell_error(sh, "FRAM device not ready");
		return -ENODEV;
	}
	if (len == 0U || len > sizeof(buf)) {
		shell_error(sh, "len must be 1..%u", (unsigned int)sizeof(buf));
		return -EINVAL;
	}
	int ret = eeprom_read(fram, off, buf, len);

	if (ret < 0) {
		shell_error(sh, "FRAM read failed: %d", ret);
		return ret;
	}
	shell_print(sh, "FRAM dump @ 0x%04lx (%u bytes, total=%u):",
		    (unsigned long)off, (unsigned int)len,
		    (unsigned int)eeprom_get_size(fram));
	print_hex_dump(sh, (uint32_t)off, buf, len);
	return 0;
#else
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);
	shell_error(sh, "No eeprom-0 alias in devicetree");
	return -ENODEV;
#endif
}

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bringup_i2c,
	SHELL_CMD(buses, NULL, "List active I2C buses from devicetree", cmd_i2c_buses),
	SHELL_CMD(scan, NULL, "Scan one or all I2C buses: scan [bus]", cmd_i2c_scan),
	SHELL_CMD(read, NULL, "Read regs: read <bus> <addr> <reg> [len]", cmd_i2c_read),
	SHELL_CMD(write, NULL, "Write regs: write <bus> <addr> <reg> <b0> [b1...]", cmd_i2c_write),
	SHELL_CMD(dump, NULL, "Dump regs: dump <bus> <addr> [start] [len]", cmd_i2c_dump),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bringup_gpio,
	SHELL_CMD(status, NULL, "Show all named control/fault GPIOs", cmd_gpio_status),
	SHELL_CMD(set, NULL, "Set output GPIO: set <name> <0|1>", cmd_gpio_set),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bringup_fram,
	SHELL_CMD(dump, NULL, "Dump FRAM bytes: dump [offset] [len]", cmd_fram_dump),
	SHELL_SUBCMD_SET_END
);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bringup,
	SHELL_CMD(summary, NULL, "Show board readiness and telemetry summary", cmd_bringup_summary),
	SHELL_CMD(i2c, &sub_bringup_i2c, "Friendly I2C scan/read/write/dump for all buses", NULL),
	SHELL_CMD(gpio, &sub_bringup_gpio, "Named control & fault GPIO commands", NULL),
	SHELL_CMD(adc, NULL, "Show scaled LPADC/ADC telemetry", cmd_bringup_adc),
	SHELL_CMD(fram, &sub_bringup_fram, "FRAM inspection commands", NULL),
	SHELL_SUBCMD_SET_END
);

SHELL_CMD_REGISTER(bringup, &sub_bringup, "Hardware bring-up and bus debug shell", NULL);
