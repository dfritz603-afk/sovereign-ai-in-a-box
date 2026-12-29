#!/bin/sh
set -eu
cd /src
export LIBGUESTFS_BACKEND=direct
# systemd resolves the service account on the guest OS before RootDirectory.
for db in passwd group; do
  guestfish --ro --format=raw -a /disk.raw -m /dev/sda4 cat "/etc/$db" > "/src/$db.before"
  awk -F: '$1=="saiagent" || $3==10001 {exit 1}' "/src/$db.before"
done
# Debian omits policycoreutils from the appliance package list.
printf '%s\n' policycoreutils > /usr/lib/x86_64-linux-gnu/guestfs/supermin.d/sovereign-packages
guestfish --format=raw -a /disk.raw -m /dev/sda4 <<'END'
mkdir-p /opt/sovereign
write-append /etc/group "saiagent:x:10001:\n"
write-append /etc/passwd "saiagent:!:10001:10001:Offline service:/nonexistent:/sbin/nologin\n"
mkdir-p /usr/local/lib
mkdir-p /etc/cloud
touch /etc/cloud/cloud-init.disabled
ln-sf /dev/null /etc/systemd/system/serial-getty@ttyS0.service
ln-sf /dev/null /etc/systemd/system/sshd.service
ln-sf /dev/null /etc/systemd/system/NetworkManager-wait-online.service
upload console.py /usr/local/lib/sovereign-console.py
upload sovereign.service /etc/systemd/system/sovereign.service
upload sovereign-console.service /etc/systemd/system/sovereign-console.service
ln-sf ../sovereign.service /etc/systemd/system/multi-user.target.wants/sovereign.service
ln-sf ../sovereign-console.service /etc/systemd/system/multi-user.target.wants/sovereign-console.service
write-append /etc/fstab "\nLABEL=sovereign /opt/sovereign ext4 defaults,nosuid,nodev,context=system_u:object_r:bin_t:s0 0 0\n"
selinux-relabel /etc/selinux/targeted/contexts/files/file_contexts /etc/systemd/system force:true
selinux-relabel /etc/selinux/targeted/contexts/files/file_contexts /usr/local/lib force:true
selinux-relabel /etc/selinux/targeted/contexts/files/file_contexts /opt force:true
selinux-relabel /etc/selinux/targeted/contexts/files/file_contexts /etc/cloud force:true
cat /etc/fstab
mount-ro /dev/sda5 /opt/sovereign
cat /opt/sovereign/app/documents/GR-2026-042.md
ll /opt/sovereign/app/models
ll /etc/systemd/system/multi-user.target.wants
getxattrs /etc/systemd/system/sovereign.service
getxattrs /usr/local/lib/sovereign-console.py
checksum sha256 /usr/local/lib/sovereign-console.py
cat /etc/systemd/system/sovereign.service
cat /etc/systemd/system/sovereign-console.service
sync
END
qemu-img convert -f raw -O qcow2 /disk.raw /sovereign.qcow2
qemu-img check /sovereign.qcow2
qemu-img info /sovereign.qcow2
