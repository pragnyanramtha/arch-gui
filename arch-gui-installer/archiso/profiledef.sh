#!/usr/bin/env bash
# shellcheck disable=SC2034

# Profile definition for Arch GUI Installer ISO
# Based on archiso releng profile with custom modifications

iso_name="arch-gui-installer"
iso_label="ARCH_GUI_$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m)"
iso_publisher="Arch GUI Installer Project <https://github.com/user/arch-gui-installer>"
iso_application="Arch Linux GUI Installer Live/Install DVD"
iso_version="$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)"
install_dir="arch"
buildmodes=('iso')
bootmodes=('bios.syslinux.mbr' 'bios.syslinux.eltorito'
           'uefi-ia32.systemd-boot.esp' 'uefi-x64.systemd-boot.esp'
           'uefi-ia32.systemd-boot.eltorito' 'uefi-x64.systemd-boot.eltorito')
arch="x86_64"
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'xz' '-Xbcj' 'x86' '-b' '1M' '-Xdict-size' '1M' '-e' 'usr/share/doc' '-e' 'usr/share/man' '-e' 'usr/share/info')
bootstrap_tarball_compression=('zstd' '-c' '-T0' '--auto-threads=logical' '--long' '-19')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/root/.gnupg"]="0:0:700"
  ["/usr/local/bin/arch-gui-installer"]="0:0:755"
  ["/usr/local/bin/start-display-manager.sh"]="0:0:755"
  ["/usr/local/share/arch-gui-installer"]="0:0:755"
  ["/etc/systemd/system/arch-gui-installer.service"]="0:0:644"
  ["/etc/sway/config"]="0:0:644"
)