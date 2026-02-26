#!/bin/bash
# GPU Monitor Installation Script v2
# Complete system installation

set -e

echo "=== GPU Monitor System Installation v2 ==="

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

echo ""
echo "Installing GPU monitor system-wide..."

# Create installation directory
sudo mkdir -p /usr/local/share/gpu-monitor
echo "✓ Created installation directory: /usr/local/share/gpu-monitor"

# Copy main files
sudo cp NV-smi.py /usr/local/share/gpu-monitor/
sudo cp NV_smi.py /usr/local/share/gpu-monitor/
sudo cp GPU-new /usr/local/share/gpu-monitor/GPU
sudo chmod +x /usr/local/share/gpu-monitor/GPU
echo "✓ Copied main files to system directory"

# Install icon
sudo mkdir -p /usr/local/share/icons/hicolor/scalable/apps
if [ -f "packaging/gpu.svg" ]; then
    sudo cp packaging/gpu.svg /usr/local/share/icons/hicolor/scalable/apps/gpu.svg
    echo "✓ Installed icon: gpu"
else
    echo "⚠ Icon file not found (packaging/gpu.svg), using system default"
fi

# Create executable in /usr/local/bin
sudo ln -sf /usr/local/share/gpu-monitor/GPU /usr/local/bin/gpu-monitor
sudo ln -sf /usr/local/bin/gpu-monitor /usr/local/bin/gpu
echo "✓ Created command aliases: gpu-monitor and gpu"

# Create desktop entry
sudo tee /usr/share/applications/gpu.desktop > /dev/null << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=GPU
GenericName=NVIDIA GPU Monitor
Comment=NVIDIA GPU Monitor with graphical interface - Three view modes (Text, Dashboard, Chart)
Exec=gpu
Icon=gpu
Terminal=false
Categories=Utility;System;Monitor;
StartupNotify=true
Keywords=gpu;nvidia;monitor;graphics;
EOF
echo "✓ Created system application menu entry"

# Update desktop shortcut
DESKTOP_FILE="$HOME/Desktop/GPU.desktop"
tee "$DESKTOP_FILE" > /dev/null << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=GPU
GenericName=NVIDIA GPU Monitor
Comment=NVIDIA GPU Monitor with graphical interface - Three view modes (Text, Dashboard, Chart)
Exec=gpu
Icon=gpu
Terminal=false
Categories=Utility;System;Monitor;
StartupNotify=true
Keywords=gpu;nvidia;monitor;graphics;
EOF
chmod +x "$DESKTOP_FILE"
echo "✓ Updated desktop shortcut"

# Create uninstall script
sudo tee /usr/local/share/gpu-monitor/uninstall.sh > /dev/null << 'EOF'
#!/bin/bash
echo "Uninstalling GPU Monitor..."
sudo rm -f /usr/local/bin/gpu-monitor
sudo rm -f /usr/local/bin/gpu
sudo rm -f /usr/share/applications/gpu.desktop
sudo rm -f /usr/local/share/icons/hicolor/scalable/apps/gpu.svg
sudo rm -rf /usr/local/share/gpu-monitor
echo "GPU Monitor has been uninstalled."
EOF
sudo chmod +x /usr/local/share/gpu-monitor/uninstall.sh

echo ""
echo "=== Installation Complete ==="
echo ""
echo "✅ GPU Monitor has been successfully installed!"
echo ""
echo "📱 How to run:"
echo "   1. Double-click 'GPU Monitor' on your desktop"
echo "   2. Run from terminal: gpu"
echo "   3. Run from terminal: gpu-monitor"
echo "   4. Find in Applications menu under 'Utilities'"
echo ""
echo "🎯 Features:"
echo "   - Three view modes: Text, Dashboard, Chart"
echo "   - Real-time GPU monitoring (updates every second)"
echo "   - Color-coded status indicators (Green/Yellow/Red)"
echo "   - Historical charts (if matplotlib installed)"
echo "   - Resizable window interface"
echo ""
echo "🔧 To uninstall:"
echo "   sudo /usr/local/share/gpu-monitor/uninstall.sh"
echo ""
echo "📄 Documentation: See README.md for more details."