#!/bin/bash
# Installation script for GPU Monitor

set -e

echo "=== GPU Monitor Installation ==="

# Check for required dependencies
echo "Checking dependencies..."

# Check for nvidia-smi
if ! command -v nvidia-smi &> /dev/null; then
    echo "ERROR: nvidia-smi not found. Please install NVIDIA drivers first."
    exit 1
fi

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found. Please install Python 3."
    exit 1
fi

# Check for tkinter
python3 -c "import tkinter" 2>/dev/null || {
    echo "ERROR: tkinter not found. Please install python3-tk."
    echo "On Ubuntu/Debian: sudo apt-get install python3-tk"
    exit 1
}

# Optional dependencies
echo "Checking optional dependencies for enhanced features..."
python3 -c "import matplotlib" 2>/dev/null && {
    echo "✓ matplotlib found - chart view available"
} || {
    echo "⚠ matplotlib not found - chart view will be limited"
    echo "  To install: sudo apt-get install python3-matplotlib python3-numpy"
}

# Install the executable
echo ""
echo "Installing GPU monitor..."

# Make the wrapper executable
chmod +x GPU

# Copy to /usr/local/bin
sudo cp GPU /usr/local/bin/gpu-monitor 2>/dev/null && echo "✓ Installed to /usr/local/bin/gpu-monitor" || {
    echo "⚠ Could not install to /usr/local/bin (using local copy instead)"
    echo "  You can run ./GPU from this directory"
}

# Install icon if available
if [ -f "packaging/gpu.svg" ]; then
    sudo mkdir -p /usr/local/share/icons/hicolor/scalable/apps
    sudo cp packaging/gpu.svg /usr/local/share/icons/hicolor/scalable/apps/gpu.svg
    echo "✓ Installed icon: gpu"
else
    echo "⚠ Icon file not found (packaging/gpu.svg), using system default"
fi

# Create desktop entry
DESKTOP_FILE="/usr/share/applications/gpu.desktop"
sudo tee "$DESKTOP_FILE" > /dev/null << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=GPU
Comment=NVIDIA GPU Monitor with graphical interface
Exec=/usr/local/bin/gpu-monitor
Icon=gpu
Terminal=false
Categories=Utility;System;
EOF

echo "✓ Created desktop application entry"

# Create symbolic link for simple command
sudo ln -sf /usr/local/bin/gpu-monitor /usr/local/bin/gpu 2>/dev/null && \
    echo "✓ Created 'gpu' command alias" || \
    echo "⚠ Could not create 'gpu' alias"

echo ""
echo "=== Installation Complete ==="
echo ""
echo "You can now run the GPU monitor in several ways:"
echo "1. Double-click 'GPU Monitor' on your desktop"
echo "2. Run from terminal: gpu-monitor"
echo "3. Run from terminal: gpu"
echo "4. Run from this directory: ./GPU"
echo ""
echo "Features:"
echo "- Three view modes (Text, Dashboard, Chart)"
echo "- Real-time GPU monitoring"
echo "- Color-coded status indicators"
echo "- Historical charts (if matplotlib installed)"
echo ""
echo "To update, simply replace the files in this directory and run this script again."