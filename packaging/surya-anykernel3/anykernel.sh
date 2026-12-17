#!/sbin/sh
# AnyKernel3 reads these properties before executing this script.
properties() { '
kernel.string=Surya experimental kernel - installation disabled
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=1
device.name1=surya
device.name2=surya_in
'; }

# Do not import ak3-core or write any block device. FBE, vendor modules and
# boot layout are not verified. This is a deliberately non-flashable package.
echo 'Installation disabled: FBE, vendor modules and boot layout unverified.'
exit 1
