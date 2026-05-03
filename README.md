# SpaceRadar - 磁盘空间雷达

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

🚀 一个现代化的磁盘空间分析工具，帮助你快速了解磁盘使用情况、发现大文件、查找重复文件，并获得智能清理建议。

## 特性

- 🔍 **快速扫描** - 递归扫描目录，实时显示进度
- 📊 **大文件发现** - 快速找到占用空间最大的文件
- 🔁 **重复文件检测** - 基于 MD5 哈希精准检测重复文件
- 🧹 **清理建议** - 智能识别可清理的缓存目录和大文件
- ♻️ **安全删除** - 移至回收站而非永久删除
- 🎨 **美观输出** - 彩色终端界面，易于阅读

## 安装

### 从源码安装

```bash
# 克隆仓库
git clone https://github.com/yourusername/space-radar.git
cd space-radar

# 安装依赖
pip install -r requirements.txt

# 安装程序
pip install -e .
```

### 使用 pip 安装

```bash
pip install space-radar
```

## 使用方法

### 扫描目录

```bash
# 扫描当前目录
space-radar scan

# 扫描指定目录
space-radar scan C:\Downloads

# 显示前 50 个最大文件
space-radar scan C:\ -n 50

# 设置最小文件大小阈值
space-radar scan C:\ -s 500MB
```

### 查看大文件

```bash
# 查看大于 100MB 的文件（默认）
space-radar largest

# 查看大于 500MB 的文件
space-radar largest -s 500MB
```

### 获取清理建议

```bash
# 分析可清理项目
space-radar suggest
space-radar suggest C:\
```

### 查找重复文件

```bash
# 查找重复文件
space-radar duplicates
space-radar duplicates C:\Users
```

### 安全删除

```bash
# 删除文件（会询问确认）
space-radar delete "C:\path\to\file"

# 删除文件（跳过确认）
space-radar delete "C:\path\to\file" -y
```

## 命令行参数

| 命令 | 说明 |
|------|------|
| `scan [PATH]` | 扫描目录并分析磁盘使用情况 |
| `largest [PATH]` | 显示最大的文件 |
| `suggest [PATH]` | 生成清理建议 |
| `duplicates [PATH]` | 查找重复文件 |
| `delete PATH` | 将文件移至回收站 |

| 选项 | 说明 |
|------|------|
| `-n, --top N` | 显示前 N 个大文件 |
| `-s, --size SIZE` | 设置最小文件大小阈值 |
| `-y, --yes` | 跳过确认直接删除 |

## 示例输出

```
🔍 正在扫描: C:\Users\Username

╭───────────────────────────────────────╮
│           📊 磁盘扫描摘要              │
├───────────────────────────────────────┤
│ 属性          值                       │
│ 扫描路径      C:\Users\Username        │
│ 总大小        256.78 GB                │
│ 文件数        125,432                  │
│ 目录数        8,956                    │
╰───────────────────────────────────────╯

╭───────────────────────────────────────╮
│      📁 最大文件 (Top 20)              │
├───────────────────────────────────────┤
│  1    12.56 GB   C:\Users\...\game.iso │
│  2     8.23 GB   D:\...\video.mkv      │
│  3     4.15 GB   C:\...\backup.zip     │
│ ...                                     │
╰───────────────────────────────────────╯
```

## 系统要求

- Python 3.10 或更高版本
- Windows/Linux/macOS

## 技术栈

- [Rich](https://github.com/Textualize/rich) - 美化终端输出
- [Click](https://github.com/pallets/click) - 命令行框架

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件
