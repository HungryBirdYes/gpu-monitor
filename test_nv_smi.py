#!/usr/bin/env python3
"""Test script for NV-smi.py functionality"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from NV_smi_test import parse_csv_output, DataManager

# Test data simulating nvidia-smi output
test_output = """0, NVIDIA GeForce RTX 2060 with Max-Q Design, 60, 29, 754, 6144, 29.50, [N/A]"""

print("Testing parse_csv_output...")
rows = parse_csv_output(test_output)
print(f"Parsed {len(rows)} rows")
for i, row in enumerate(rows):
    print(f"Row {i}:")
    for key, value in row.items():
        print(f"  {key}: {value!r}")

print("\nTesting DataManager with simulated data...")
# Create a mock nvidia-smi command
import tempfile
import subprocess

# Create a script that outputs test data
test_script = """#!/usr/bin/env python3
print("0, NVIDIA GeForce RTX 2060 with Max-Q Design, 60, 29, 754, 6144, 29.50, [N/A]")
"""

with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
    f.write(test_script)
    test_path = f.name

try:
    os.chmod(test_path, 0o755)
    
    # Monkey patch shutil.which to return our test script
    import shutil
    original_which = shutil.which
    
    def mock_which(cmd):
        if cmd == "nvidia-smi":
            return test_path
        return original_which(cmd)
    
    shutil.which = mock_which
    
    # Also monkey patch the run_nvidia_smi function
    import NV_smi_test
    original_run_nvidia_smi = NV_smi_test.run_nvidia_smi
    
    def mock_run_nvidia_smi():
        return 0, test_output
    
    NV_smi_test.run_nvidia_smi = mock_run_nvidia_smi
    
    # Test DataManager
    dm = DataManager()
    success = dm.update()
    print(f"DataManager.update() returned: {success}")
    if success:
        print(f"GPU count: {dm.gpu_count}")
        print(f"Current data: {dm.current_data}")
        
        # Test getting GPU data
        gpu_data = dm.get_gpu_data(0)
        print(f"GPU 0 data: {gpu_data}")
        
        # Test history
        util_history = dm.get_gpu_history(0, "utilization.gpu")
        print(f"Utilization history (should have 1 entry): {util_history}")
        
        timestamps = dm.get_timestamps()
        print(f"Timestamps (should have 1 entry): {timestamps}")
    
finally:
    # Clean up
    os.unlink(test_path)
    shutil.which = original_which
    NV_smi_test.run_nvidia_smi = original_run_nvidia_smi

print("\nTest completed.")