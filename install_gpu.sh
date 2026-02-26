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
