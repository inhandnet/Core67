// SPDX-License-Identifier: GPL-2.0+
/*
 * (C) Copyright 2014
 * DENX Software Engineering
 * Heiko Schocher <hs@denx.de>
 *
 * Based on:
 * (C) Copyright 2008 Semihalf
 *
 * (C) Copyright 2000-2004
 * DENX Software Engineering
 * Wolfgang Denk, wd@denx.de
 *
 * Updated-by: Prafulla Wadaskar <prafulla@marvell.com>
 *		FIT image specific code abstracted from mkimage.c
 *		some functions added to address abstraction
 *
 * All rights reserved.
 */

#include "mkimage.h"
#include "fit_common.h"
#include <image.h>
#include <u-boot/crc.h>

void usage(char *cmdname)
{
	fprintf(stderr, "Usage: %s -f fit file -k key file [-c config name] [-s]\n"
			 "          -f ==> set fit file which should be checked'\n"
			 "          -k ==> set key .dtb file which contains the key'\n"
			 "          -s ==> verify the signed SPL firmware FIT and all payloads\n"
			 "          -c ==> set the configuration name'\n",
		cmdname);
	exit(EXIT_FAILURE);
}

/*
 * K3 SPL authenticates the signed configuration and hashes each payload
 * before processing its TI certificate. The OS loader instead expects an
 * unwrapped FDT at byte zero and does not check a firmware payload.
 */
static int verify_spl_fit(const void *fit, const void *key)
{
	int conf = fit_conf_get_node(fit, NULL);
	int node = fdt_path_offset(key, "/signature/key-custMpk");
	const char *required;
	int len;

	if (node < 0 || conf < 0)
		return -1;
	required = fdt_getprop(key, node, "required", &len);
	if (!required || len != sizeof("conf") ||
	    memcmp(required, "conf", sizeof("conf")))
		return -1;
	if (fdt_subnode_offset(fit, conf, "signature") < 0 ||
	    fdt_path_offset(fit, "/images/uboot/hash") < 0 ||
	    fdt_path_offset(fit, "/images/fdt-0/hash") < 0 ||
	    fit_config_verify(fit, conf))
		return -1;

	return fit_all_image_verify(fit) ? 0 : -1;
}

int main(int argc, char **argv)
{
	bool spl = false;
	int ffd = -1;
	int kfd = -1;
	struct stat fsbuf;
	struct stat ksbuf;
	void *fit_blob;
	char *fdtfile = NULL;
	char *keyfile = NULL;
	char *config_name = NULL;
	char cmdname[256];
	int ret;
	void *key_blob;
	int c;

	strncpy(cmdname, *argv, sizeof(cmdname) - 1);
	cmdname[sizeof(cmdname) - 1] = '\0';
	while ((c = getopt(argc, argv, "f:k:c:s")) != -1)
		switch (c) {
		case 's':
			spl = true;
			break;
		case 'f':
			fdtfile = optarg;
			break;
		case 'k':
			keyfile = optarg;
			break;
		case 'c':
			config_name = optarg;
			break;
		default:
			usage(cmdname);
			break;
	}

	if (spl && config_name)
		usage(cmdname);
	if (!fdtfile) {
		fprintf(stderr, "%s: Missing fdt file\n", *argv);
		usage(*argv);
	}
	if (!keyfile) {
		fprintf(stderr, "%s: Missing key file\n", *argv);
		usage(*argv);
	}

	ffd = mmap_fdt(cmdname, fdtfile, 0, &fit_blob, &fsbuf, false, true);
	if (ffd < 0)
		return EXIT_FAILURE;
	kfd = mmap_fdt(cmdname, keyfile, 0, &key_blob, &ksbuf, false, true);
	if (kfd < 0)
		return EXIT_FAILURE;

	image_set_host_blob(key_blob);
	ret = spl ? verify_spl_fit(fit_blob, key_blob) :
		fit_check_sign(fit_blob, key_blob, config_name);
	if (!ret) {
		ret = EXIT_SUCCESS;
		fprintf(stderr, "Signature check OK\n");
	} else {
		ret = EXIT_FAILURE;
		fprintf(stderr, "Signature check bad (error %d)\n", ret);
	}

	(void) munmap((void *)fit_blob, fsbuf.st_size);
	(void) munmap((void *)key_blob, ksbuf.st_size);

	close(ffd);
	close(kfd);
	exit(ret);
}
