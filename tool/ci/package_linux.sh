#!/usr/bin/env bash
# Package a Flutter Linux release bundle as a .tar.gz and a .deb.
#
# Usage: bash tool/ci/package_linux.sh <bundle-dir> <output-dir>
#
# Output: <output-dir>/QFLIPyFlow-<version>-linux-x64.tar.gz
#         <output-dir>/QFLIPyFlow-<version>-linux-amd64.deb
# The .deb installs the bundle to /opt/qfli-pyflow. Flutter resolves data/ and
# lib/ beside the real executable, so /usr/bin/qfli-pyflow is a launcher script.
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "::error::usage: package_linux.sh <bundle-dir> <output-dir>"
  exit 2
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
bundle="$(cd "$1" && pwd)"
mkdir -p "$2"
output="$(cd "$2" && pwd)"

binary_name="qfli_python"
application_id="com.azurekiln.qfli.pyflow"
package_name="qfli-pyflow"
install_dir="/opt/$package_name"
version="$(bash "$root/tool/ci/app_version.sh")"

if [ -z "$version" ]; then
  echo "::error::pubspec.yaml holds no version"
  exit 1
fi
if [ ! -x "$bundle/$binary_name" ]; then
  echo "::error::Bundle executable is missing: $bundle/$binary_name"
  exit 1
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# Portable archive: the bundle under one versioned top-level directory.
tar_name="QFLIPyFlow-$version-linux-x64"
mkdir -p "$work/tar/$tar_name"
cp -a "$bundle/." "$work/tar/$tar_name/"
cp "$root/LICENSE" "$work/tar/$tar_name/LICENSE"
cp "$root/native/LICENSE-MicroPython" "$work/tar/$tar_name/LICENSE-MicroPython"
tar -C "$work/tar" -czf "$output/$tar_name.tar.gz" "$tar_name"

# Debian package tree.
deb_root="$work/deb"
mkdir -p "$deb_root/DEBIAN" "$deb_root$install_dir" "$deb_root/usr/bin" \
  "$deb_root/usr/share/applications" "$deb_root/usr/share/pixmaps" \
  "$deb_root/usr/share/doc/$package_name"
cp -a "$bundle/." "$deb_root$install_dir/"

cat > "$deb_root/usr/bin/$package_name" <<EOF
#!/bin/sh
exec $install_dir/$binary_name "\$@"
EOF

# The runner calls g_set_prgname with the application ID, so the window class
# equals the desktop file name.
cat > "$deb_root/usr/share/applications/$application_id.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=QFLIPyFlow
Comment=Python IDE with a local MicroPython runtime
Exec=$package_name
Icon=$application_id
Terminal=false
Categories=Development;IDE;
StartupWMClass=$application_id
EOF

cp "$root/assets/app_icon.png" "$deb_root/usr/share/pixmaps/$application_id.png"

{
  echo "QFLIPyFlow is distributed under the GNU General Public License version 3."
  echo "It embeds MicroPython, which is distributed under the MIT license."
  echo
  echo "=== LICENSE ==="
  cat "$root/LICENSE"
  echo
  echo "=== LICENSE-MicroPython ==="
  cat "$root/native/LICENSE-MicroPython"
} > "$deb_root/usr/share/doc/$package_name/copyright"

find "$deb_root" -type d -exec chmod 0755 {} +
find "$deb_root" -type f -exec chmod 0644 {} +
chmod 0755 "$deb_root$install_dir/$binary_name" "$deb_root/usr/bin/$package_name"

installed_kib="$(du -sk --exclude=DEBIAN "$deb_root" | cut -f1)"
cat > "$deb_root/DEBIAN/control" <<EOF
Package: $package_name
Version: $version
Architecture: amd64
Maintainer: azurekiln2333 <1665673737@qq.com>
Installed-Size: $installed_kib
Depends: libc6 (>= 2.35), libstdc++6, libgtk-3-0, libglib2.0-0, libsecret-1-0
Section: devel
Priority: optional
Homepage: https://github.com/azurekiln2333/qflistudio-python
Description: Python IDE with a local MicroPython runtime
 QFLIPyFlow edits and runs Python code on the device.
 The package is built on Ubuntu 22.04 and is not signed.
EOF

deb_name="QFLIPyFlow-$version-linux-amd64.deb"
dpkg-deb --build --root-owner-group "$deb_root" "$output/$deb_name" >/dev/null

echo "$output/$tar_name.tar.gz"
echo "$output/$deb_name"
