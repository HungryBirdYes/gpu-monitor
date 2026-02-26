#!/usr/bin/env python3
"""
NVIDIA SMI Monitor with Multiple View Modes
Enhanced version with text view, dashboard view, and chart view

Features:
1. Three view modes:
   - Text View: Traditional text-based display
   - Dashboard View: Visual progress bars with color-coded status
   - Chart View: Real-time line charts showing historical trends (requires matplotlib)

2. Real-time updates: Refreshes every second
3. Resizable window: Default size 720x420, but can be resized freely
4. History tracking: Stores 60 seconds of data for chart view
5. Color-coded status indicators:
   - Green: Normal (below 70%)
   - Yellow: Warning (70-90%)
   - Red: Danger (above 90%)

Usage:
   python3 NV-smi.py

Requirements:
   - nvidia-smi command (from NVIDIA driver)
   - Python 3.x with tkinter
   - Optional: matplotlib and numpy for chart view

If matplotlib is not available, chart view will show a warning message.

View Switching:
   Use the dropdown menu in the top-right corner to switch between views.
"""

import csv
import shutil
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Tuple, Optional, Any
from collections import deque
import math
import numpy as np
import threading

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

TRAY_AVAILABLE = False

REFRESH_SECONDS = 1
HISTORY_SIZE = 60  # Store 60 seconds of history

QUERY_FIELDS = [
    ("index", "Index"),
    ("name", "Name"),
    ("temperature.gpu", "Temp (C)"),
    ("utilization.gpu", "GPU Util (%)"),
    ("memory.used", "Mem Used (MiB)"),
    ("memory.total", "Mem Total (MiB)"),
    ("power.draw", "Power (W)"),
    ("power.limit", "Power Limit (W)"),
]

# Color schemes for different states
COLOR_NORMAL = "#2ecc71"  # Green
COLOR_WARNING = "#f39c12"  # Yellow
COLOR_DANGER = "#e74c3c"  # Red
COLOR_BACKGROUND = "#ecf0f1"  # Light gray
COLOR_TEXT = "#2c3e50"  # Dark blue


def create_tray_icon_image(
    size: int = 64,
    util: Optional[float] = None,
    temp: Optional[float] = None,
    mem_percent: Optional[float] = None,
):
    """Create a simple tray icon image."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    padding = size // 8
    bar_width = (size - padding * 4) // 3
    util_height = int((util or 0.0) / 100.0 * (size - padding * 2))
    temp_height = int(((temp or 0.0) / 100.0) * (size - padding * 2))
    mem_height = int((mem_percent or 0.0) / 100.0 * (size - padding * 2))
    bar_heights = [util_height, temp_height, mem_height]
    colors = [(46, 204, 113, 255), (243, 156, 18, 255), (52, 152, 219, 255)]
    for i in range(3):
        x0 = padding + i * (bar_width + padding)
        y0 = size - padding - bar_heights[i]
        x1 = x0 + bar_width
        y1 = size - padding
        draw.rectangle([x0, y0, x1, y1], fill=colors[i])
    return image


def run_nvidia_smi() -> Tuple[int, str]:
    """Run nvidia-smi command and return exit code and output."""
    args = [
        "nvidia-smi",
        f"--query-gpu={','.join(field for field, _ in QUERY_FIELDS)}",
        "--format=csv,noheader,nounits",
    ]
    result = subprocess.run(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout


def parse_csv_output(output: str) -> List[Dict[str, str]]:
    """Parse CSV output from nvidia-smi."""
    rows: List[Dict[str, str]] = []
    reader = csv.reader(line for line in output.splitlines() if line.strip())
    for values in reader:
        record: dict[str, str] = {}
        for (field, _), value in zip(QUERY_FIELDS, values):
            record[field] = value.strip()
        rows.append(record)
    return rows


def get_color_for_value(value: float, thresholds: Tuple[float, float]) -> str:
    """Get color based on value and thresholds."""
    if value < thresholds[0]:
        return COLOR_NORMAL
    elif value < thresholds[1]:
        return COLOR_WARNING
    else:
        return COLOR_DANGER


class DataManager:
    """Manages GPU data collection and history."""
    
    def __init__(self) -> None:
        self.gpu_count = 0
        self.current_data: List[Dict[str, str]] = []
        self.history: List[deque] = []
        self.timestamps: deque = deque(maxlen=HISTORY_SIZE)
        
    def update(self) -> bool:
        """Fetch new data from nvidia-smi."""
        if shutil.which("nvidia-smi") is None:
            return False
            
        code, output = run_nvidia_smi()
        if code != 0:
            return False
            
        self.current_data = parse_csv_output(output)
        self.gpu_count = len(self.current_data)
        
        # Initialize history if needed
        if not self.history:
            for _ in range(self.gpu_count):
                self.history.append(deque(maxlen=HISTORY_SIZE))
                
        # Add current data to history
        for i, gpu_data in enumerate(self.current_data):
            history_entry = {}
            for field, _ in QUERY_FIELDS:
                try:
                    history_entry[field] = float(gpu_data.get(field, 0))
                except ValueError:
                    history_entry[field] = 0.0
            self.history[i].append(history_entry)
            
        self.timestamps.append(time.time())
        return True
        
    def get_gpu_data(self, gpu_index: int) -> Dict[str, str]:
        """Get current data for a specific GPU."""
        if 0 <= gpu_index < len(self.current_data):
            return self.current_data[gpu_index]
        return {}
        
    def get_gpu_history(self, gpu_index: int, field: str) -> List[float]:
        """Get historical data for a specific GPU and field."""
        if 0 <= gpu_index < len(self.history):
            return [entry.get(field, 0.0) for entry in self.history[gpu_index]]
        return []
        
    def get_timestamps(self) -> List[float]:
        """Get list of timestamps."""
        return list(self.timestamps)


class BaseView(ttk.Frame):
    """Base class for all views."""
    
    def __init__(self, parent: ttk.Frame, data_manager: DataManager) -> None:
        super().__init__(parent)
        self.data_manager = data_manager
        self.gpu_count = 0
        self.widgets = []
        
    def update_view(self) -> None:
        """Update the view with current data."""
        raise NotImplementedError
        
    def clear_view(self) -> None:
        """Clear all widgets from the view."""
        for widget in self.widgets:
            widget.destroy()
        self.widgets.clear()


class TextView(BaseView):
    """Text-based view showing GPU information as labels."""
    
    def __init__(self, parent: ttk.Frame, data_manager: DataManager) -> None:
        super().__init__(parent, data_manager)
        self.gpu_frames: List[ttk.LabelFrame] = []
        self.gpu_labels: List[List[ttk.Label]] = []
        
    def update_view(self) -> None:
        """Update text view with current data."""
        current_data = self.data_manager.current_data
        
        if len(current_data) != len(self.gpu_frames):
            self.clear_view()
            self.build_view()
            
        for i, (gpu_data, labels) in enumerate(zip(current_data, self.gpu_labels)):
            for (field, label_name), label_widget in zip(QUERY_FIELDS, labels):
                value = gpu_data.get(field, "--")
                label_widget.configure(text=f"{label_name}: {value}")
                
    def build_view(self) -> None:
        """Build the text view layout."""
        current_data = self.data_manager.current_data
        
        for i, gpu_data in enumerate(current_data):
            title = f"GPU {gpu_data.get('index', '?')} - {gpu_data.get('name', 'Unknown')}"
            frame = ttk.LabelFrame(self, text=title, padding=10)
            frame.pack(fill="x", pady=6, padx=10)
            self.gpu_frames.append(frame)
            
            labels = []
            for _, label_name in QUERY_FIELDS:
                label = ttk.Label(frame, text=f"{label_name}: --")
                label.pack(anchor="w", pady=2)
                labels.append(label)
                self.widgets.append(label)
            self.gpu_labels.append(labels)
            self.widgets.append(frame)
            
    def clear_view(self) -> None:
        """Clear the text view."""
        for frame in self.gpu_frames:
            frame.destroy()
        self.gpu_frames.clear()
        self.gpu_labels.clear()
        self.widgets.clear()


class DashboardView(BaseView):
    """Dashboard view with progress bars and visual indicators."""
    
    def __init__(self, parent: ttk.Frame, data_manager: DataManager) -> None:
        super().__init__(parent, data_manager)
        self.gpu_frames: List[ttk.LabelFrame] = []
        self.progress_bars: List[List[ttk.Progressbar]] = []
        self.value_labels: List[List[ttk.Label]] = []
        
    def update_view(self) -> None:
        """Update dashboard view with current data."""
        current_data = self.data_manager.current_data
        
        if len(current_data) != len(self.gpu_frames):
            self.clear_view()
            self.build_view()
            
        for i, gpu_data in enumerate(current_data):
            # Update GPU utilization progress bar
            try:
                util = float(gpu_data.get("utilization.gpu", 0))
                self.progress_bars[i][0]["value"] = util
                # Determine which style to use based on value
                if util < 70:
                    style_name = "Normal.Horizontal.TProgressbar"
                elif util < 90:
                    style_name = "Warning.Horizontal.TProgressbar"
                else:
                    style_name = "Danger.Horizontal.TProgressbar"
                self.progress_bars[i][0].configure(style=style_name)
                self.value_labels[i][0].configure(text=f"{util:.1f}%")
            except ValueError:
                pass
                
            # Update memory usage progress bar
            try:
                mem_used = float(gpu_data.get("memory.used", 0))
                mem_total = float(gpu_data.get("memory.total", 1))
                mem_percent = (mem_used / mem_total) * 100 if mem_total > 0 else 0
                self.progress_bars[i][1]["value"] = mem_percent
                # Determine which style to use based on value
                if mem_percent < 70:
                    style_name = "Normal.Horizontal.TProgressbar"
                elif mem_percent < 90:
                    style_name = "Warning.Horizontal.TProgressbar"
                else:
                    style_name = "Danger.Horizontal.TProgressbar"
                self.progress_bars[i][1].configure(style=style_name)
                self.value_labels[i][1].configure(text=f"{mem_used:.0f}/{mem_total:.0f} MiB ({mem_percent:.1f}%)")
            except ValueError:
                pass
                
            # Update temperature
            try:
                temp = float(gpu_data.get("temperature.gpu", 0))
                color = get_color_for_value(temp, (70, 85))
                self.value_labels[i][2].configure(text=f"{temp:.1f}°C", foreground=color)
            except ValueError:
                pass
                
            # Update power
            try:
                power = float(gpu_data.get("power.draw", 0))
                power_limit = float(gpu_data.get("power.limit", 1))
                power_percent = (power / power_limit) * 100 if power_limit > 0 else 0
                color = get_color_for_value(power_percent, (70, 90))
                self.value_labels[i][3].configure(text=f"{power:.1f}/{power_limit:.1f} W", foreground=color)
            except ValueError:
                pass
                
    def build_view(self) -> None:
        """Build the dashboard view layout."""
        current_data = self.data_manager.current_data
        
        # Create custom progress bar styles with safe names
        style = ttk.Style()
        if not style.theme_use():
            style.theme_use("clam")
        
        # Create styles for different states - use "Horizontal.TProgressbar" as base
        style.configure("Normal.Horizontal.TProgressbar", troughcolor=COLOR_BACKGROUND,
                       background=COLOR_NORMAL, lightcolor=COLOR_NORMAL, darkcolor=COLOR_NORMAL)
        style.configure("Warning.Horizontal.TProgressbar", troughcolor=COLOR_BACKGROUND,
                       background=COLOR_WARNING, lightcolor=COLOR_WARNING, darkcolor=COLOR_WARNING)
        style.configure("Danger.Horizontal.TProgressbar", troughcolor=COLOR_BACKGROUND,
                       background=COLOR_DANGER, lightcolor=COLOR_DANGER, darkcolor=COLOR_DANGER)
        
        for i, gpu_data in enumerate(current_data):
            title = f"GPU {gpu_data.get('index', '?')} - {gpu_data.get('name', 'Unknown')}"
            frame = ttk.LabelFrame(self, text=title, padding=15)
            frame.pack(fill="x", pady=8, padx=10)
            self.gpu_frames.append(frame)
            
            # GPU Utilization
            util_frame = ttk.Frame(frame)
            util_frame.pack(fill="x", pady=5)
            ttk.Label(util_frame, text="GPU Utilization:", width=15, anchor="w").pack(side="left")
            progress1 = ttk.Progressbar(util_frame, length=200, mode="determinate", 
                                       style="Normal.Horizontal.TProgressbar")
            progress1.pack(side="left", padx=10)
            value_label1 = ttk.Label(util_frame, text="0%", width=15)
            value_label1.pack(side="left")
            
            # Memory Usage
            mem_frame = ttk.Frame(frame)
            mem_frame.pack(fill="x", pady=5)
            ttk.Label(mem_frame, text="Memory Usage:", width=15, anchor="w").pack(side="left")
            progress2 = ttk.Progressbar(mem_frame, length=200, mode="determinate",
                                       style="Normal.Horizontal.TProgressbar")
            progress2.pack(side="left", padx=10)
            value_label2 = ttk.Label(mem_frame, text="0/0 MiB (0%)")
            value_label2.pack(side="left")
            
            # Temperature
            temp_frame = ttk.Frame(frame)
            temp_frame.pack(fill="x", pady=5)
            ttk.Label(temp_frame, text="Temperature:", width=15, anchor="w").pack(side="left")
            value_label3 = ttk.Label(temp_frame, text="0°C", foreground=COLOR_NORMAL)
            value_label3.pack(side="left", padx=10)
            
            # Power Usage
            power_frame = ttk.Frame(frame)
            power_frame.pack(fill="x", pady=5)
            ttk.Label(power_frame, text="Power Usage:", width=15, anchor="w").pack(side="left")
            value_label4 = ttk.Label(power_frame, text="0/0 W", foreground=COLOR_NORMAL)
            value_label4.pack(side="left", padx=10)
            
            self.progress_bars.append([progress1, progress2])
            self.value_labels.append([value_label1, value_label2, value_label3, value_label4])
            
            # Add all widgets to tracking list
            for widget in [frame, util_frame, mem_frame, temp_frame, power_frame, 
                          progress1, progress2, value_label1, value_label2, value_label3, value_label4]:
                self.widgets.append(widget)
                
    def clear_view(self) -> None:
        """Clear the dashboard view."""
        for frame in self.gpu_frames:
            frame.destroy()
        self.gpu_frames.clear()
        self.progress_bars.clear()
        self.value_labels.clear()
        self.widgets.clear()


class ChartView(BaseView):
    """Chart view showing historical data with matplotlib."""
    
    def __init__(self, parent: ttk.Frame, data_manager: DataManager) -> None:
        super().__init__(parent, data_manager)
        if not MATPLOTLIB_AVAILABLE:
            self.no_matplotlib_label = ttk.Label(self, 
                text="Matplotlib not available. Please install matplotlib for chart view.",
                foreground="red", font=("TkDefaultFont", 10))
            self.no_matplotlib_label.pack(pady=50)
            self.widgets.append(self.no_matplotlib_label)
            return
            
        self.figures: List[Figure] = []
        self.canvases: List[FigureCanvasTkAgg] = []
        self.axes: List[List[Any]] = []
        self.lines: List[List[Any]] = []
        
    def update_view(self) -> None:
        """Update chart view with current data."""
        if not MATPLOTLIB_AVAILABLE:
            return
            
        current_data = self.data_manager.current_data
        
        if len(current_data) != len(self.figures):
            self.clear_view()
            self.build_view()
            
        timestamps = self.data_manager.get_timestamps()
        if not timestamps:
            return
            
        # Convert timestamps to relative time in seconds
        base_time = timestamps[0]
        relative_times = [(t - base_time) for t in timestamps]
        
        for gpu_index in range(len(current_data)):
            # Update GPU utilization line
            util_data = self.data_manager.get_gpu_history(gpu_index, "utilization.gpu")
            if len(util_data) == len(relative_times):
                self.lines[gpu_index][0].set_data(relative_times, util_data)
                self.axes[gpu_index][0].relim()
                self.axes[gpu_index][0].autoscale_view()
                
            # Update temperature line
            temp_data = self.data_manager.get_gpu_history(gpu_index, "temperature.gpu")
            if len(temp_data) == len(relative_times):
                self.lines[gpu_index][1].set_data(relative_times, temp_data)
                self.axes[gpu_index][1].relim()
                self.axes[gpu_index][1].autoscale_view()
                
            # Update memory usage line
            mem_data = self.data_manager.get_gpu_history(gpu_index, "memory.used")
            if len(mem_data) == len(relative_times):
                self.lines[gpu_index][2].set_data(relative_times, mem_data)
                self.axes[gpu_index][2].relim()
                self.axes[gpu_index][2].autoscale_view()
                
            self.canvases[gpu_index].draw()
            
    def build_view(self) -> None:
        """Build the chart view layout."""
        if not MATPLOTLIB_AVAILABLE:
            return
            
        current_data = self.data_manager.current_data
        
        for gpu_index, gpu_data in enumerate(current_data):
            # Create figure with subplots
            fig = Figure(figsize=(8, 6), dpi=80)
            
            # Create 3 subplots
            ax1 = fig.add_subplot(311)
            ax2 = fig.add_subplot(312)
            ax3 = fig.add_subplot(313)
            
            # Configure subplots
            ax1.set_title(f"GPU {gpu_data.get('index', '?')} - {gpu_data.get('name', 'Unknown')}")
            ax1.set_ylabel("GPU Util (%)")
            ax1.grid(True, alpha=0.3)
            
            ax2.set_ylabel("Temp (°C)")
            ax2.grid(True, alpha=0.3)
            
            ax3.set_ylabel("Mem Used (MiB)")
            ax3.set_xlabel("Time (seconds)")
            ax3.grid(True, alpha=0.3)
            
            # Create initial empty lines
            line1, = ax1.plot([], [], 'b-', linewidth=2)
            line2, = ax2.plot([], [], 'r-', linewidth=2)
            line3, = ax3.plot([], [], 'g-', linewidth=2)
            
            # Create canvas
            canvas = FigureCanvasTkAgg(fig, master=self)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
            
            # Store references
            self.figures.append(fig)
            self.canvases.append(canvas)
            self.axes.append([ax1, ax2, ax3])
            self.lines.append([line1, line2, line3])
            self.widgets.append(canvas.get_tk_widget())
            
    def clear_view(self) -> None:
        """Clear the chart view."""
        for canvas in self.canvases:
            canvas.get_tk_widget().destroy()
        self.figures.clear()
        self.canvases.clear()
        self.axes.clear()
        self.lines.clear()
        self.widgets.clear()


class SmiApp:
    """Main application with view switching capability."""
    
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("NVIDIA SMI Monitor")
        # Don't set fixed geometry to allow resizing

        self.tray_icon = None
        self.is_hidden = False
        self.is_quitting = False
        
        # Initialize data manager
        self.data_manager = DataManager()
        
        # Create header
        self.create_header()
        
        # Create content area
        self.content = ttk.Frame(root, padding=(10, 0, 10, 10))
        self.content.pack(fill="both", expand=True)
        
        # Create status bar
        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(root, textvariable=self.status_var, foreground="red")
        self.status_label.pack(fill="x", padx=10, pady=(0, 10))
        
        # Initialize views
        self.current_view: Optional[BaseView] = None
        self.views = {
            "text": TextView(self.content, self.data_manager),
            "dashboard": DashboardView(self.content, self.data_manager),
            "chart": ChartView(self.content, self.data_manager)
        }
        
        # Start with text view
        self.switch_view("text")

        # Setup tray icon if available
        self.setup_tray()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Start refresh timer
        self.refresh()
        
    def create_header(self) -> None:
        """Create application header with view switcher."""
        header = ttk.Frame(self.root, padding=10)
        header.pack(fill="x")
        
        # Title
        ttk.Label(header, text="NVIDIA SMI Monitor", 
                 font=("TkDefaultFont", 14, "bold")).pack(side="left")
        
        # View switcher
        view_frame = ttk.Frame(header)
        view_frame.pack(side="right")
        
        ttk.Label(view_frame, text="View:").pack(side="left", padx=(0, 5))
        
        self.view_var = tk.StringVar(value="text")
        view_combo = ttk.Combobox(view_frame, textvariable=self.view_var,
                                 values=["text", "dashboard", "chart"],
                                 state="readonly", width=12)
        view_combo.pack(side="left")
        view_combo.bind("<<ComboboxSelected>>", self.on_view_changed)
        
        # Update time label
        self.updated_var = tk.StringVar(value="")
        ttk.Label(view_frame, textvariable=self.updated_var).pack(side="left", padx=(10, 0))
        
    def on_view_changed(self, event=None) -> None:
        """Handle view selection change."""
        view_name = self.view_var.get()
        self.switch_view(view_name)
        
    def switch_view(self, view_name: str) -> None:
        """Switch to the specified view."""
        if self.current_view:
            self.current_view.pack_forget()
            
        self.current_view = self.views.get(view_name)
        if self.current_view:
            self.current_view.pack(fill="both", expand=True)
            
    def refresh(self) -> None:
        """Refresh data and update views."""
        success = self.data_manager.update()
        
        if not success:
            self.status_var.set("Failed to get GPU data. Is nvidia-smi installed?")
        else:
            self.status_var.set("")
            self.updated_var.set(time.strftime("Updated: %H:%M:%S"))
            
            # Update current view
            if self.current_view:
                self.current_view.update_view()

            self.update_tray_title()
            self.update_tray_icon()
                
        # Schedule next refresh
        self.root.after(int(REFRESH_SECONDS * 1000), self.refresh)

    def setup_tray(self) -> None:
        """Create a system tray icon if dependencies are available."""
        try:
            import pystray
        except Exception:
            return

        icon_image = create_tray_icon_image()
        if icon_image is None:
            return

        menu = pystray.Menu(
            pystray.MenuItem("Show", self.on_tray_show),
            pystray.MenuItem("Hide", self.on_tray_hide),
            pystray.MenuItem("Quit", self.on_tray_quit),
        )
        self.tray_icon = pystray.Icon("nvidia-smi-monitor", icon_image, "NVIDIA SMI Monitor", menu)
        def _run_tray() -> None:
            try:
                self.tray_icon.run()
            except Exception:
                self.root.after(0, self._disable_tray)

        try:
            thread = threading.Thread(target=_run_tray, daemon=True)
            thread.start()
        except Exception:
            self.tray_icon = None

    def _disable_tray(self) -> None:
        """Disable tray icon after a failed start."""
        self.tray_icon = None

    def on_tray_show(self, icon=None, item=None) -> None:
        """Show the main window."""
        self.root.after(0, self.show_window)

    def on_tray_hide(self, icon=None, item=None) -> None:
        """Hide the main window."""
        self.root.after(0, self.hide_window)

    def on_tray_quit(self, icon=None, item=None) -> None:
        """Quit the application from tray menu."""
        self.root.after(0, self.quit_app)

    def on_close(self) -> None:
        """Handle window close action."""
        if self.tray_icon and not self.is_quitting:
            self.hide_window()
            return
        self.quit_app()

    def show_window(self) -> None:
        """Restore and focus the main window."""
        self.is_hidden = False
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_window(self) -> None:
        """Hide the main window without quitting."""
        self.is_hidden = True
        self.root.withdraw()

    def quit_app(self) -> None:
        """Clean up tray and exit."""
        if self.is_quitting:
            return
        self.is_quitting = True
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()

    def update_tray_title(self) -> None:
        """Update tray tooltip with latest GPU summary."""
        if not self.tray_icon:
            return
        title = self.build_tray_title()
        try:
            self.tray_icon.title = title
        except Exception:
            pass

    def update_tray_icon(self) -> None:
        """Update tray icon image with current GPU stats."""
        if not self.tray_icon or not self.data_manager.current_data:
            return

        gpu = self.data_manager.current_data[0]
        try:
            util = float(gpu.get("utilization.gpu", 0))
        except ValueError:
            util = 0.0
        try:
            temp = float(gpu.get("temperature.gpu", 0))
        except ValueError:
            temp = 0.0
        try:
            mem_used = float(gpu.get("memory.used", 0))
            mem_total = float(gpu.get("memory.total", 1))
            mem_percent = (mem_used / mem_total) * 100 if mem_total > 0 else 0.0
        except ValueError:
            mem_percent = 0.0

        image = create_tray_icon_image(util=util, temp=temp, mem_percent=mem_percent)
        if image is None:
            return
        try:
            self.tray_icon.icon = image
        except Exception:
            pass

    def build_tray_title(self) -> str:
        """Build a concise summary for the tray tooltip."""
        if not self.data_manager.current_data:
            return "NVIDIA SMI Monitor"
        gpu = self.data_manager.current_data[0]
        try:
            util = float(gpu.get("utilization.gpu", 0))
        except ValueError:
            util = 0.0
        try:
            temp = float(gpu.get("temperature.gpu", 0))
        except ValueError:
            temp = 0.0
        try:
            mem_used = float(gpu.get("memory.used", 0))
            mem_total = float(gpu.get("memory.total", 0))
        except ValueError:
            mem_used = 0.0
            mem_total = 0.0
        index = gpu.get("index", "0")
        return f"GPU {index}: {util:.0f}% {temp:.0f}C {mem_used:.0f}/{mem_total:.0f} MiB"


def main() -> int:
    """Main entry point."""
    root = tk.Tk()
    ttk.Style().theme_use("clam")
    
    # Set minimum window size
    root.minsize(720, 420)
    
    # Allow window resizing
    root.resizable(True, True)
    
    app = SmiApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())