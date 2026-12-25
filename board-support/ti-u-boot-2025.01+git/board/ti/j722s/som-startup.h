/* SPDX-License-Identifier: GPL-2.0+ */
/*
 * Core67 A/B and optional factory provisioning.
 * Copyright (C) 2026 Beijing InHand Networks Technology Co., Ltd.
 */
#ifndef _SOM_STARTUP_H
#define _SOM_STARTUP_H

#include <linux/types.h>
#include <u-boot/sha512.h>

struct blk_desc;

/* Device type. The shared code turns it into a kernel argument. */
enum som_device_type { SOM_DEV_HS_FS, SOM_DEV_HS_SE, SOM_DEV_UNKNOWN };

/* Result of bsp_efuse_check() */
enum som_efuse_result {
	SOM_EFUSE_OK = 0,
	SOM_EFUSE_BAD_DATA,
	SOM_EFUSE_KEY_MISMATCH,
	SOM_EFUSE_DEFAULT_KEY,
};

/* ---- Hooks in the board file -------------------------------------------- */

/* Boot medium of the ROM: 0 for eMMC, 1 for SD, negative when unknown */
int bsp_boot_device(void);
/* SD card present: raw level of the card detect pin, no debouncing */
bool bsp_sd_card_inserted(void);
/* Security state of the device */
enum som_device_type bsp_device_type(void);
/* Console argument of the kernel command line */
const char *bsp_console_args(void);
/* Load address and size limit of the FIT, within the DRAM of the product */
ulong bsp_fit_load_addr(void);
ulong bsp_fit_max_size(void);

/* eFuse: check that PMIC and VPP are reachable, burn, release, cold reset */
int bsp_efuse_hw_ready(void);
int bsp_efuse_burn(const u8 *blob, size_t length);
void bsp_efuse_hw_release(void);
int bsp_pmic_cold_reset(void);
/*
 * Compare the key writer data with the key that signed the running loader and
 * refuse the TI default key. Returns the key hash with SOM_EFUSE_OK.
 */
enum som_efuse_result bsp_efuse_check(struct blk_desc *desc, const u8 *blob,
				      size_t length, u8 key[SHA512_SUM_LEN]);

/* ---- Shared flow (som-startup.c) ---------------------------------------- */
int startup_boot(void);

#endif /* _SOM_STARTUP_H */
