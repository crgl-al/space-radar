"""磁盘扫描核心模块

负责递归扫描目录，计算文件大小和目录占用。
"""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generator, Optional
from rich.progress import Progress, TaskID, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn


@dataclass
class FileInfo:
    """文件信息"""
    path: str
    size: int
    is_dir: bool = False
    
    @property
    def size_mb(self) -> float:
        return self.size / (1024 * 1024)
    
    @property
    def size_gb(self) -> float:
        return self.size / (1024 * 1024 * 1024)


@dataclass
class ScanResult:
    """扫描结果"""
    root_path: str
    total_size: int = 0
    total_files: int = 0
    total_dirs: int = 0
    largest_files: list[FileInfo] = field(default_factory=list)
    dir_sizes: dict[str, int] = field(default_factory=dict)
    
    @property
    def total_size_gb(self) -> float:
        return self.total_size / (1024 * 1024 * 1024)


class DiskScanner:
    """磁盘扫描器"""
    
    def __init__(self, min_file_size: int = 100 * 1024 * 1024):  # 默认 100MB
        self.min_file_size = min_file_size
        self._file_count = 0
        self._dir_count = 0
        self._total_size = 0
        self._largest_files: list[FileInfo] = []
        self._dir_sizes: dict[str, int] = {}
        self._scanning = False
        
    def scan(
        self, 
        path: str, 
        progress: Optional[Progress] = None,
        task_id: Optional[TaskID] = None
    ) -> ScanResult:
        """扫描指定路径
        
        Args:
            path: 要扫描的路径
            progress: Rich 进度条（可选）
            task_id: 进度条任务 ID
            
        Returns:
            ScanResult: 扫描结果
        """
        self._reset()
        self._scanning = True
        
        try:
            root_path = os.path.abspath(path)
            
            for root, dirs, files in os.walk(root_path):
                if not self._scanning:
                    break
                    
                # 统计目录
                self._dir_count += len(dirs)
                
                # 计算当前目录大小
                dir_size = 0
                
                for filename in files:
                    if not self._scanning:
                        break
                        
                    filepath = os.path.join(root, filename)
                    try:
                        size = os.path.getsize(filepath)
                        self._file_count += 1
                        self._total_size += size
                        dir_size += size
                        
                        # 记录大文件
                        if size >= self.min_file_size:
                            self._largest_files.append(FileInfo(filepath, size))
                            
                    except (OSError, PermissionError):
                        # 跳过无法访问的文件
                        continue
                
                # 记录目录大小
                self._dir_sizes[root] = dir_size
                
                # 更新进度
                if progress and task_id is not None:
                    progress.update(
                        task_id,
                        completed=self._file_count,
                        description=f"[cyan]扫描中:[/] {os.path.basename(root) or root}"
                    )
            
            # 排序并截取最大的文件
            self._largest_files.sort(key=lambda x: x.size, reverse=True)
            self._largest_files = self._largest_files[:100]
            
            return ScanResult(
                root_path=root_path,
                total_size=self._total_size,
                total_files=self._file_count,
                total_dirs=self._dir_count,
                largest_files=self._largest_files,
                dir_sizes=self._dir_sizes
            )
            
        finally:
            self._scanning = False
    
    def stop(self):
        """停止扫描"""
        self._scanning = False
    
    def _reset(self):
        """重置状态"""
        self._file_count = 0
        self._dir_count = 0
        self._total_size = 0
        self._largest_files = []
        self._dir_sizes = {}


def format_size(size: int) -> str:
    """格式化文件大小
    
    Args:
        size: 字节数
        
    Returns:
        str: 格式化后的大小字符串
    """
    if size < 1024:
        return f"{size} B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.2f} KB"
    elif size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} MB"
    else:
        return f"{size / (1024 * 1024 * 1024):.2f} GB"
