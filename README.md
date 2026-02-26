# NVIDIA SMI Monitor - 增强图形化版本

一个具有多种视图模式的 NVIDIA GPU 监控工具，提供更直观的图形化显示。

## 功能特性

### 1. 三种视图模式

- **文本视图**：传统的文本标签显示，保持与原版兼容
- **仪表盘视图**：彩色进度条和可视化指示器，直观显示百分比和状态
- **图表视图**：实时折线图显示历史趋势（需要 matplotlib）

### 2. 图形化特性

- 彩色进度条显示 GPU 利用率和内存使用率
- 颜色编码状态指示（绿/黄/红表示正常/警告/危险）
- 温度计式温度显示
- 实时折线图显示历史数据趋势
- 界面可自由调整大小

### 3. 技术特性

- 实时数据更新（每秒刷新）
- 60秒历史数据存储
- 模块化设计，便于扩展
- 支持多 GPU 显示
- 优雅的错误处理

## 安装要求

### 基本要求

- Python 3.x
- NVIDIA 驱动程序（包含 `nvidia-smi` 命令）
- Tkinter（通常随 Python 安装）

### 可选依赖（用于图表视图）

```bash
sudo apt-get install python3-matplotlib python3-numpy
# 或使用 pip
pip3 install matplotlib numpy
```

### 可选依赖（用于系统托盘）

```bash
pip3 install pystray pillow
```

提示：Linux 下的托盘实现依赖桌面环境，部分环境可能需要额外的系统组件。

#### Linux 系统组件（示例）

Ubuntu/Debian:

```bash
sudo apt-get install gir1.2-ayatanaappindicator3-0.1 libgtk-3-0
```

Fedora:

```bash
sudo dnf install libayatana-appindicator-gtk3 gtk3
```

Arch:

```bash
sudo pacman -S libayatana-appindicator gtk3
```

## 使用方法

### 运行程序

```bash
python3 NV-smi.py
```

### 视图切换

程序启动后，使用右上角的下拉菜单切换视图：

- **Text**: 文本视图
- **Dashboard**: 仪表盘视图  
- **Chart**: 图表视图（需要 matplotlib）

### 界面操作

- 窗口可自由调整大小（默认 720x420）
- 实时数据每秒更新
- 状态栏显示错误信息或更新时间
- 关闭窗口时自动隐藏到托盘（安装托盘依赖后）

## 界面说明

### 仪表盘视图

- **GPU 利用率**：进度条显示百分比，颜色根据使用率变化
- **内存使用**：进度条显示已用/总量和百分比
- **温度**：数字显示，颜色根据温度变化
- **功耗**：数字显示实际功耗/功耗限制

### 图表视图

- **GPU 利用率趋势**：蓝色折线
- **温度趋势**：红色折线
- **内存使用趋势**：绿色折线
- X轴：时间（秒）
- 自动缩放和网格线

## 颜色编码

| 状态 | 颜色 | 条件 |
|------|------|------|
| 正常 | 绿色 | < 70% 使用率 / < 70°C |
| 警告 | 黄色 | 70-90% 使用率 / 70-85°C |
| 危险 | 红色 | > 90% 使用率 / > 85°C |

## 项目结构

```
NV-smi.py
├── DataManager           # 数据管理层
│   ├── update()         # 获取和解析数据
│   ├── get_gpu_data()   # 获取当前 GPU 数据
│   └── get_gpu_history() # 获取历史数据
├── BaseView             # 视图基类
├── TextView             # 文本视图
├── DashboardView        # 仪表盘视图
├── ChartView            # 图表视图
└── SmiApp              # 主应用程序
    ├── create_header()  # 创建标题和视图切换器
    ├── switch_view()    # 切换视图
    └── refresh()        # 定时刷新
```

## 故障排除

### 常见问题

1. **"nvidia-smi not found"**: 确保 NVIDIA 驱动程序已安装
2. **Matplotlib 导入错误**: 安装 matplotlib 包
3. **界面无法显示**: 确保 Tkinter 已安装

### 测试

```bash
# 检查 nvidia-smi 是否可用
which nvidia-smi

# 检查 Python 导入
python3 -c "import tkinter; import numpy; import matplotlib; print('All imports OK')"

# 测试数据解析
python3 -c "
import sys
sys.path.insert(0, '.')
from NV_smi import parse_csv_output
test_data = '0, NVIDIA GPU, 60, 29, 754, 6144, 29.50, 80.00'
print(parse_csv_output(test_data))
"
```

## 版本历史

### v2.0 (当前版本)

- 添加三种视图模式
- 实现仪表盘视图（进度条、颜色编码）
- 实现图表视图（实时折线图）
- 添加界面可调整大小功能
- 重构为模块化架构

### v1.0 (原始版本)

- 基本文本显示
- 每秒刷新
- 简单错误处理

## 许可证

开源项目，可用于个人和商业用途。

## 贡献

欢迎提交问题和改进建议！

---

**提示**: 如果不需要图表功能，可以不安装 matplotlib，程序会自动检测并显示友好提示。
