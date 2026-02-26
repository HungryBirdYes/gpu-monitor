#!/bin/bash
# Build script for GPU Monitor executable

set -e  # Exit on error

echo "=== Building GPU Monitor Executable ==="

# Choose Python interpreter (prefer local venv)
PYTHON="python3"
if [ -x ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
fi

# Check if PyInstaller is installed
if ! "$PYTHON" -m PyInstaller --version &> /dev/null; then
    echo "PyInstaller not found. Please install it first (pip3 install --user pyinstaller)."
    exit 1
fi

echo "Cleaning previous builds..."
rm -rf build/ dist/ GPU.spec

echo "Preparing icon..."
# If icon.ico doesn't exist, create a simple one
if [ ! -f icon.ico ]; then
    echo "Creating default icon..."
    # Create a simple icon using imagemagick if available
    if command -v convert &> /dev/null; then
        convert -size 64x64 xc:#2ecc71 -fill "#3498db" -draw "circle 32,32 32,10" icon.png
        convert icon.png icon.ico
        rm icon.png
    else
        echo "ImageMagick not available, skipping icon creation"
    fi
fi

echo "Creating executable with PyInstaller..."
# Create executable named "GPU"
ICON_ARG=""
if [ -f icon.ico ]; then
    ICON_ARG="--icon=icon.ico"
fi

"$PYTHON" -m PyInstaller --name="GPU" \
    --onefile \
    --windowed \
    $ICON_ARG \
    --add-data="/usr/share/fonts/truetype/dejavu:fonts" \
    --hidden-import="tkinter" \
    --hidden-import="matplotlib" \
    --hidden-import="numpy" \
    --hidden-import="PIL" \
    --clean \
    NV-smi.py

echo "Build complete!"
echo "Executable location: dist/GPU"
echo ""

# Create desktop shortcut
DESKTOP_PATH="$HOME/Desktop"
DESKTOP_FILE="$DESKTOP_PATH/GPU.desktop"

echo "Creating desktop shortcut..."
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=GPU
Comment=NVIDIA GPU Monitor with graphical interface
Exec=$PWD/dist/GPU
Icon=gpu
Terminal=false
Categories=Utility;System;Monitor;
EOF

chmod +x "$DESKTOP_FILE"
echo "Desktop shortcut created: $DESKTOP_FILE"

# Create installation script
cat > install_gpu.sh << EOF
#!/bin/bash
# Installation script for GPU Monitor

echo "Installing GPU Monitor..."
echo "Copying executable to /usr/local/bin..."
sudo cp dist/GPU /usr/local/bin/gpu-monitor

echo "Creating system menu entry..."
sudo tee /usr/share/applications/gpu-monitor.desktop << DESKTOP
[Desktop Entry]
Version=1.0
Type=Application
Name=GPU Monitor
Comment=NVIDIA GPU Monitor with graphical interface
Exec=/usr/local/bin/gpu-monitor
Terminal=false
Categories=Utility;System;
DESKTOP

echo "Installation complete!"
echo "You can run it from the terminal with: gpu-monitor"
echo "Or find it in your applications menu as 'GPU Monitor'"
EOF

chmod +x install_gpu.sh
echo ""
echo "To install system-wide, run: ./install_gpu.sh"
echo "To run directly: ./dist/GPU"