/* SPDX-License-Identifier: GPL-2.0+ */
/*
 * Configuration header file for K3 J722S SoC family
 *
 * Copyright (C) 2024 Texas Instruments Incorporated - https://www.ti.com/
 */

#ifndef __CONFIG_J722S_EVM_H
#define __CONFIG_J722S_EVM_H

/* Now for the remaining common defines */
#include <configs/ti_armv7_common.h>
#ifdef CONFIG_SOM_AB
#include <configs/som-layout.h>
#define CFG_ENV_FLAGS_LIST_STATIC SOM_BOOTCTL_FLAGS
#endif

#endif /* __CONFIG_J722S_EVM_H */
