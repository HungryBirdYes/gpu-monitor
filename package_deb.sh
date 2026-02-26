#!/bin/bash
# Build a deb package for GPU Monitor

set -e

VERSION="${1:-2.1.0}"
PKG_NAME="gpu-monitor"
ARCH="all"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="$ROOT_DIR/.build"
PKG_DIR="$BUILD_DIR/${PKG_NAME}_${VERSION}"

rm -rf "$BUILD_DIR"
mkdir -p "$PKG_DIR/DEBIAN"
mkdir -p "$PKG_DIR/usr/bin"
mkdir -p "$PKG_DIR/usr/share/$PKG_NAME"
mkdir -p "$PKG_DIR/usr/share/applications"
mkdir -p "$PKG_DIR/usr/share/icons/hicolor/scalable/apps"

cat > "$PKG_DIR/DEBIAN/control" << EOF
Package: $PKG_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Depends: python3, python3-tk
Maintainer: GPU Monitor Packager
Description: NVIDIA GPU monitor with multiple views and tray support
 GPU monitoring tool with text, dashboard, and chart views.
EOF

cat > "$PKG_DIR/usr/bin/gpu" << 'EOF'
#!/bin/bash
# GPU Monitor launcher

APP_DIR="/usr/share/gpu-monitor"
if [ ! -f "$APP_DIR/NV-smi.py" ]; then
    echo "NV-smi.py not found in $APP_DIR"
    exit 1
fi

python3 "$APP_DIR/NV-smi.py"
EOF
chmod +x "$PKG_DIR/usr/bin/gpu"

cp "$ROOT_DIR/NV-smi.py" "$PKG_DIR/usr/share/$PKG_NAME/"
if [ -f "$ROOT_DIR/NV_smi.py" ]; then
    cp "$ROOT_DIR/NV_smi.py" "$PKG_DIR/usr/share/$PKG_NAME/"
fi

if [ -f "$ROOT_DIR/packaging/gpu.desktop" ]; then
    cp "$ROOT_DIR/packaging/gpu.desktop" "$PKG_DIR/usr/share/applications/gpu.desktop"
else
    echo "Missing packaging/gpu.desktop" >&2
    exit 1
fi

if [ -f "$ROOT_DIR/packaging/gpu.svg" ]; then
    cp "$ROOT_DIR/packaging/gpu.svg" "$PKG_DIR/usr/share/icons/hicolor/scalable/apps/gpu.svg"
fi

OUTPUT_DEB="$BUILD_DIR/${PKG_NAME}_${VERSION}_${ARCH}.deb"

dpkg-deb --build "$PKG_DIR" "$OUTPUT_DEB"

echo "Deb package created: $OUTPUT_DEB"
