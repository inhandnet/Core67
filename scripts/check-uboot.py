# SPDX-License-Identifier: Apache-2.0
"""Verify Core67 control trees, binaries and environment without executing target code."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

if not __debug__:
    raise SystemExit("Assertions must be enabled")
out = Path(sys.argv[1])
first = out.with_name(out.name + '-r5')
cores = {'AM6734':4}[sys.argv[2]]
def config(directory):
    return dict(line.split('=',1) for line in (directory/'.config').read_text().splitlines() if line.startswith('CONFIG_'))
cfg = config(out)
def opt(name):
    return cfg.get('CONFIG_'+name, 'n')
for key in ('ARM64 TEE OPTEE OPTEE_SERVICE_DISCOVERY DM_RNG RNG_OPTEE NO_NET OF_UPSTREAM SUPPORT_EMMC_BOOT SPL_SERIAL SPL_MMC SPL_FS_FAT SPL_BOARD_INIT MMC_SDHCI_AM654 BOARD_LATE_INIT OF_BOARD_SETUP OF_SYSTEM_SETUP').split():
    assert opt(key)=='y', key
for key in ('SPL_DM_RNG MEASURED_BOOT ARMV8_SEC_FIRMWARE_SUPPORT NET NET_LWIP DM_ETH CMD_NET CMD_FUSE CMD_FUSE_WRITEBUFF K3_FUSE CMD_DFU DFU DFU_MMC SPL_DFU CMD_USB_MASS_STORAGE USB_GADGET NET_RANDOM_ETHADDR TI_AM65_CPSW_NUSS CADENCE_QSPI SPL_SPI_LOAD SPL_SPI_FLASH_SUPPORT MULTI_DTB_FIT SPL_MULTI_DTB_FIT').split():
    assert opt(key)=='n', key
assert opt('DEFAULT_DEVICE_TREE')=='"ti/k3-j722s-evm"'
assert opt('SPL_FS_LOAD_PAYLOAD_NAME')=='"u-boot.img"'
# The parts of tispl.bin follow each other without a gap from the start of the memory.
assert [int(opt(k),0) for k in ('K3_ATF_LOAD_ADDR','SPL_TEXT_BASE')]==[0x80000000,0x80080000]
if opt('SOM_AB')=='y':
    assert opt('SYS_REDUNDAND_ENVIRONMENT')=='y'
    assert [int(opt(k),0) for k in ('SYS_MMC_ENV_DEV','SYS_MMC_ENV_PART','ENV_SIZE','ENV_OFFSET','ENV_OFFSET_REDUND')]==[0,0,0x2000,0x40000,0x60000]
if opt('SOM_AB')=='n':
    assert opt('BOOTCOMMAND')=='"run envboot; run bootcmd_ti_mmc; bootflow scan -lb"'
    env = (out/'include/generated/environment.h').read_text()
    assert 'dfu_alt_info' not in env
    for key in ('bootpart=1:2','bootdir=/boot','mmcdev=1','console=ttyS2,115200n8','boot_targets=mmc0 mmc1'):
        assert key in env, key
r5 = config(first)
for key in ('CPU_V7R','SPL_BOARD_INIT','SOM_PMIC_WDT_HOLD','K3_LOAD_SYSFW','K3_DDRSS','SPL_MMC','SPL_FS_FAT'):
    assert r5.get('CONFIG_'+key)=='y', key
assert r5['CONFIG_DEFAULT_DEVICE_TREE']=='"k3-j722s-r5-evm"'
report = {'soc':sys.argv[2],'cores':cores,'files':{}}
bus='/bus@f0000'
for base,name,dt in [(out,'u-boot','dts/dt.dtb'), (out,'spl/u-boot-spl','spl/dts/dt-spl.dtb'), (first,'spl/u-boot-spl','spl/dts/dt-spl.dtb')]:
    spl = name.startswith('spl/')
    file = base/dt
    def get(node, prop=None, flags=()):
        return subprocess.check_output(['fdtget',*flags,file,node,*([prop] if prop else [])],text=True).strip()
    def children(node):
        return get(node,flags=['-l']).splitlines()
    def props(node):
        return get(node,flags=['-p']).splitlines()
    assert get('/','model')=='InHand Core67'
    assert get('/','compatible')=='inhand,core67 ti,j722s'
    assert get('/memory@80000000','reg',['-t','x'])=='0 80000000 0 40000000'
    for region, bounds in [('tfa@80000000', '0 80000000 0 80000'), ('optee@9e800000', '0 9e800000 0 1800000')]:
        node = '/reserved-memory/' + region
        assert get(node, 'reg', ['-t','x']) == bounds and 'no-map' in props(node), node
    assert get('/chosen','stdout-path')=='serial2:115200n8'
    mmc0,mmc1=bus+'/mmc@fa10000',bus+'/mmc@fa00000'
    pins=bus+'/pinctrl@f4000/core67-%s-default-pins'
    for alias,path,group,count in [('serial2',bus+'/serial@2800000','uart0',2),('mmc1',mmc1,'mmc1',7),('','/regulator-vdd-sd-dv','sd-dv',1)]:
        if alias:
            assert get('/aliases',alias)==path
            assert get(path,'status')=='okay'
        node=pins%group
        assert get(path,'pinctrl-0')==get(node,'phandle')
        assert len(get(node,'pinctrl-single,pins',['-t','x']).split())==count*2
    assert get('/aliases','mmc0')==mmc0 and get(mmc0,'status')=='okay'
    assert get(mmc0,'bus-width')=='8' and 'non-removable' in props(mmc0) and 'mmc-hs400-1_8v' not in props(mmc0)
    assert get(mmc1,'bus-width')=='4' and get(mmc1,'max-frequency')=='50000000'
    assert {'no-1-8-v','disable-wp'} <= set(props(mmc1))
    # SDR50, SDR104 and DDR50 stay off even when the controller reports them.
    assert get(mmc1,'sdhci-caps-mask',['-t','x'])=='7 0'
    pmic=bus+'/bus@b00000/i2c@2b200000'
    assert get(pmic,'status')=='okay' and get(pmic+'/pmic@48','compatible')=='ti,tps65224-q1'
    # Missing regulators makes tps65941_bind() fail before the SPL console.
    chip=pmic+'/pmic@48'
    assert 'regulators' in children(chip), (file, 'missing PMIC regulators')
    assert 'buck1' in children(chip+'/regulators'), (file, 'missing PMIC buck1')
    supply=chip+'/regulators/buck1'
    assert get(supply,'regulator-name')=='vdd_io_1v8'
    for bound in ('min','max'):
        assert get(supply,'regulator-'+bound+'-microvolt')=='1800000', (file, bound)
    assert {'regulator-always-on','regulator-boot-on'} <= set(props(supply)), file
    if base==first:
        for option in ('CONFIG_PMIC_TPS65941','CONFIG_DM_REGULATOR_TPS65941'):
            assert r5.get(option)=='y', option
        assert get('/aliases','remoteproc0') and get('/a53@0','compatible')=='ti,am654-rproc'
        limit = int(r5['CONFIG_SPL_MAX_SIZE'],0)
        payload = (first/'spl/u-boot-spl.bin').read_bytes()
        assert payload==(first/'spl/u-boot-spl-nodtb.bin').read_bytes()+file.read_bytes()
        assert len(payload) <= limit, (len(payload), limit)
        assert b'PMIC watchdog: on hold' in payload
    elif not spl:
        assert 'binman' in children('/')
        assert get('/firmware/optee','compatible')=='linaro,optee-tz'
        assert get('/firmware/optee','method')=='smc'
        assert get('/firmware/optee','status',['-d','okay'])=='okay'
        assert 'kaslr-seed' not in props('/chosen'), 'KASLR needs a fresh seed at boot'
        assert file.read_bytes()==(out/'dts/upstream/src/arm64/ti/k3-j722s-evm.dtb').read_bytes()
        assert sorted(n for n in children('/cpus') if n.startswith('cpu@'))==['cpu@'+str(i) for i in range(cores)]
        for node in (bus+'/ethernet@8000000',bus+'/bus@fc00000/spi@fc40000',bus+'/usb@f900000',bus+'/usb@f920000'):
            assert get(node,'status')=='disabled', node
    else:
        assert not {'ethernet@8000000','bus@fc00000'} & set(children(bus))
        assert (out/'spl/u-boot-spl-nodtb.bin').stat().st_size % 8 == 0
    if base==out:
        payload = (out/(name+'.bin')).read_bytes()
        assert payload==(out/(name+'-nodtb.bin')).read_bytes()+file.read_bytes()
        for marker in (b'serialnumber=', b'vendor-mac=', b'cannot restore the eMMC partition',
                       b'cannot read eMMC module records'):
            assert (marker in payload) == (not spl), (name, marker)
        for marker in (b'module identity unavailable', b'Net:   ', b'No ethernet found'):
            assert marker not in payload, (name, marker)
    for artifact in (dt,name,name+'.bin'):
        data=(base/artifact).read_bytes()
        report['files'][base.name+'/'+artifact]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
print(json.dumps(report,indent=2))
print('PASS')
