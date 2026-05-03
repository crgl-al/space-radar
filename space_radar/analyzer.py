"""磁盘分析模块

负责分析扫描结果，生成报告和建议。
"""

import os
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .scanner import FileInfo, ScanResult, format_size


# 常见缓存目录模式
CACHE_PATTERNS = [
    "__pycache__",
    ".pyc",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    ".npm",
    ".yarn",
    "vendor/bundle",
    ".gradle/caches",
    ".ivy2/cache",
    "target/debug",
    "target/release",
    ".cargo/registry",
]

# 大文件类型
LARGE_FILE_EXTENSIONS = {
    ".exe", ".msi", ".zip", ".rar", ".7z", ".tar", ".gz",
    ".mp4", ".mkv", ".avi", ".mov", ".wmv",
    ".iso", ".dmg", ".img",
    ".pdf",
}

# 可清理的系统目录
CLEANABLE_PATTERNS = [
    "Temp",
    "temp",
    "tmp",
    "cache",
    "Cache",
    ".cache",
]


@dataclass
class DuplicateGroup:
    """重复文件组"""
    size: int
    files: list[str]
    
    @property
    def wasted_space(self) -> int:
        """浪费的空间（保留一个文件）"""
        return self.size * (len(self.files) - 1)


@dataclass
class CleanupSuggestion:
    """清理建议"""
    path: str
    size: int
    reason: str
    is_dir: bool = False


class DiskAnalyzer:
    """磁盘分析器"""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
    
    def analyze(self, result: ScanResult, top_n: int = 20) -> None:
        """分析扫描结果并显示报告
        
        Args:
            result: 扫描结果
            top_n: 显示前 N 个大文件
        """
        self._print_summary(result)
        self._print_largest_files(result, top_n)
    
    def _print_summary(self, result: ScanResult) -> None:
        """打印摘要信息"""
        table = Table(title="📊 磁盘扫描摘要", show_header=False, box=None)
        table.add_column("属性", style="cyan")
        table.add_column("值", style="green")
        
        table.add_row("扫描路径", result.root_path)
        table.add_row("总大小", format_size(result.total_size))
        table.add_row("文件数", f"{result.total_files:,}")
        table.add_row("目录数", f"{result.total_dirs:,}")
        
        self.console.print(table)
        self.console.print()
    
    def _print_largest_files(self, result: ScanResult, top_n: int) -> None:
        """打印最大文件列表"""
        if not result.largest_files:
            self.console.print("[yellow]未发现大于阈值的大文件[/yellow]")
            return
        
        table = Table(
            title=f"📁 最大文件 (Top {min(top_n, len(result.largest_files))})",
            show_lines=True
        )
        table.add_column("序号", justify="right", style="dim")
        table.add_column("大小", justify="right", style="cyan")
        table.add_column("文件路径", style="white")
        
        for i, file_info in enumerate(result.largest_files[:top_n], 1):
            size_str = format_size(file_info.size)
            table.add_row(str(i), size_str, file_info.path)
        
        self.console.print(table)
    
    def find_duplicates(self, path: str, progress_callback=None) -> list[DuplicateGroup]:
        """查找重复文件
        
        Args:
            path: 要扫描的路径
            progress_callback: 进度回调函数
            
        Returns:
            list[DuplicateGroup]: 重复文件组列表
        """
        # 第一步：按大小分组
        size_groups: dict[int, list[str]] = defaultdict(list)
        
        for root, _, files in os.walk(path):
            for filename in files:
                filepath = os.path.join(root, filename)
                try:
                    size = os.path.getsize(filepath)
                    if size > 0:  # 忽略空文件
                        size_groups[size].append(filepath)
                except (OSError, PermissionError):
                    continue
        
        # 只保留有多个文件的组
        potential_duplicates = {
            size: files for size, files in size_groups.items() 
            if len(files) > 1
        }
        
        # 第二步：计算哈希值
        duplicate_groups: list[DuplicateGroup] = []
        
        for size, files in potential_duplicates.items():
            hash_groups: dict[str, list[str]] = defaultdict(list)
            
            for filepath in files:
                if progress_callback:
                    progress_callback(filepath)
                    
                try:
                    file_hash = self._calculate_md5(filepath)
                    hash_groups[file_hash].append(filepath)
                except (OSError, PermissionError):
                    continue
            
            # 只保留有多个文件（内容相同）的组
            for file_hash, hash_files in hash_groups.items():
                if len(hash_files) > 1:
                    duplicate_groups.append(DuplicateGroup(
                        size=size,
                        files=hash_files
                    ))
        
        # 按浪费空间排序
        duplicate_groups.sort(key=lambda x: x.wasted_space, reverse=True)
        return duplicate_groups
    
    def _calculate_md5(self, filepath: str, chunk_size: int = 8192) -> str:
        """计算文件 MD5 哈希"""
        md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                md5.update(chunk)
        return md5.hexdigest()
    
    def generate_cleanup_suggestions(self, path: str) -> list[CleanupSuggestion]:
        """生成清理建议
        
        Args:
            path: 要分析的路径
            
        Returns:
            list[CleanupSuggestion]: 清理建议列表
        """
        suggestions: list[CleanupSuggestion] = []
        
        for root, dirs, files in os.walk(path):
            # 检查缓存目录
            for dirname in dirs[:]:  # 使用切片复制列表以便修改
                dirpath = os.path.join(root, dirname)
                
                # 检查是否匹配缓存目录模式
                for pattern in CACHE_PATTERNS:
                    if pattern in dirname:
                        try:
                            dir_size = self._get_dir_size(dirpath)
                            if dir_size > 1024 * 1024:  # 大于 1MB
                                suggestions.append(CleanupSuggestion(
                                    path=dirpath,
                                    size=dir_size,
                                    reason=f"缓存目录 ({pattern})",
                                    is_dir=True
                                ))
                                dirs.remove(dirname)  # 跳过进入这个目录
                        except (OSError, PermissionError):
                            pass
                        break
                
                # 检查可清理目录
                if dirname in CLEANABLE_PATTERNS:
                    try:
                        dir_size = self._get_dir_size(dirpath)
                        if dir_size > 10 * 1024 * 1024:  # 大于 10MB
                            suggestions.append(CleanupSuggestion(
                                path=dirpath,
                                size=dir_size,
                                reason=f"临时/缓存目录 ({dirname})",
                                is_dir=True
                            ))
                            dirs.remove(dirname)
                    except (OSError, PermissionError):
                        pass
            
            # 检查大文件
            for filename in files:
                filepath = os.path.join(root, filename)
                
                # 检查大文件类型
                ext = os.path.splitext(filename)[1].lower()
                if ext in LARGE_FILE_EXTENSIONS:
                    try:
                        size = os.path.getsize(filepath)
                        if size > 100 * 1024 * 1024:  # 大于 100MB
                            suggestions.append(CleanupSuggestion(
                                path=filepath,
                                size=size,
                                reason=f"大文件类型 ({ext})"
                            ))
                    except (OSError, PermissionError):
                        pass
        
        # 按大小排序
        suggestions.sort(key=lambda x: x.size, reverse=True)
        return suggestions
    
    def _get_dir_size(self, path: str) -> int:
        """计算目录大小"""
        total = 0
        for root, _, files in os.walk(path):
            for filename in files:
                filepath = os.path.join(root, filename)
                try:
                    total += os.path.getsize(filepath)
                except (OSError, PermissionError):
                    continue
        return total
    
    def print_duplicates(self, duplicates: list[DuplicateGroup]) -> None:
        """打印重复文件报告"""
        if not duplicates:
            self.console.print("[green]✓ 未发现重复文件[/green]")
            return
        
        total_wasted = sum(g.wasted_space for g in duplicates)
        
        # 打印摘要
        self.console.print(Panel(
            f"[bold]发现 {len(duplicates)} 组重复文件[/bold]\n"
            f"可节省空间: [cyan]{format_size(total_wasted)}[/cyan]",
            title="🔍 重复文件检测"
        ))
        self.console.print()
        
        # 打印每组
        for i, group in enumerate(duplicates[:20], 1):  # 最多显示 20 组
            self.console.print(f"[bold yellow]组 {i}:[/] 浪费空间: [cyan]{format_size(group.wasted_space)}[/cyan]")
            for filepath in group.files:
                self.console.print(f"  • {filepath}")
            self.console.print()
    
    def print_cleanup_suggestions(self, suggestions: list[CleanupSuggestion]) -> None:
        """打印清理建议"""
        if not suggestions:
            self.console.print("[green]✓ 未发现可清理项目[/green]")
            return
        
        total_size = sum(s.size for s in suggestions)
        
        # 打印摘要
        self.console.print(Panel(
            f"[bold]发现 {len(suggestions)} 个可清理项目[/bold]\n"
            f"可释放空间: [cyan]{format_size(total_size)}[/cyan]",
            title="🧹 清理建议"
        ))
        self.console.print()
        
        # 打印表格
        table = Table(show_lines=True)
        table.add_column("序号", justify="right", style="dim")
        table.add_column("大小", justify="right", style="cyan")
        table.add_column("类型", style="yellow")
        table.add_column("路径", style="white")
        
        for i, suggestion in enumerate(suggestions, 1):
            table.add_row(
                str(i),
                format_size(suggestion.size),
                suggestion.reason,
                suggestion.path
            )
        
        self.console.print(table)
