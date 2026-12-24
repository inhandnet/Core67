// SPDX-License-Identifier: GPL-2.0+
/*
 * Core67-EVM boot-medium and signed FIT hooks.
 * Copyright (C) 2026 Beijing InHand Networks Technology Co., Ltd.
 */
#include <command.h>
#include <dm.h>
#include <mmc.h>
#include <sdhci.h>
#include <dm/device-internal.h>
#include <dm/ofnode.h>
#include <linux/err.h>
#include <linux/sizes.h>
#include "../../../arch/arm/mach-k3/common.h"
#include "som-startup.h"

/* The A53 SPL records the medium. The boot mode register only has the first choice. */
int bsp_boot_device(void)
{
	const char *dev = ofnode_read_chosen_string("u-boot,spl-boot-device");

	if (dev && strstr(dev, "mmc@fa10000"))
		return 0;
	if (dev && strstr(dev, "mmc@fa00000"))
		return 1;
	return -ENODEV;
}

bool bsp_sd_card_inserted(void)
{
	struct mmc *mmc = find_mmc_device(1);
	struct sdhci_host *host;

	if (!mmc || device_probe(mmc->dev))
		return false;
	host = mmc->priv;
	return host && (sdhci_readl(host, SDHCI_PRESENT_STATE) & SDHCI_CARD_DETECT_PIN_LEVEL);
}

enum som_device_type bsp_device_type(void)
{
	switch (get_device_type()) {
	case K3_DEVICE_TYPE_HS_FS:
		return SOM_DEV_HS_FS;
	case K3_DEVICE_TYPE_HS_SE:
		return SOM_DEV_HS_SE;
	default:
		return SOM_DEV_UNKNOWN;
	}
}

const char *bsp_console_args(void)
{
	return "console=ttyS2,115200n8";
}

ulong bsp_fit_load_addr(void)
{
	return 0x85000000UL;
}

ulong bsp_fit_max_size(void)
{
	return SZ_64M;
}

static int do_startup(struct cmd_tbl *cmdtp, int flag, int argc,
		      char *const argv[])
{
	return startup_boot();
}

U_BOOT_CMD(startup, 1, 0, do_startup,
	   "boot a signed A/B slot", "");
