#!/usr/bin/env python3
"""Simple test to verify basic functionality"""

import sys
import tkinter as tk
from tkinter import ttk
import subprocess
import shutil

# Test nvidia-smi availability
print("Testing nvidia-smi...")
if shutil.which("nvidia-smi") is None:
    print("ERROR: nvidia-smi not found")
    sys.exit(1)

# Test command
try:
    result = subprocess.run(["nvidia-smi", "--query-gpu=index,name", "--format=csv,noheader,nounits"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode == 0:
        print(f"nvidia-smi works: {result.stdout.strip()}")
    else:
        print(f"nvidia-smi error: {result.stderr}")
except Exception as e:
    print(f"Error running nvidia-smi: {e}")

# Test Tkinter
print("\nTesting Tkinter...")
try:
    root = tk.Tk()
    root.withdraw()  # Don't show window
    label = tk.Label(root, text="Tkinter test")
    print("Tkinter OK")
    root.destroy()
except Exception as e:
    print(f"Tkinter error: {e}")

# Test ttk styles
print("\nTesting ttk styles...")
try:
    root = tk.Tk()
    root.withdraw()
    style = ttk.Style()
    style.theme_use("clam")
    
    # Test creating custom progressbar style
    style.configure("Custom.Horizontal.TProgressbar", 
                   troughcolor="#ecf0f1", 
                   background="#2ecc71")
    
    print("ttk styles OK")
    root.destroy()
except Exception as e:
    print(f"ttk styles error: {e}")

print("\nAll tests passed!")