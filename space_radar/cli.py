"""SpaceRadar 命令行界面

磁盘空间雷达 - 帮助用户快速了解磁盘使用情况。
"""

import os
import sys
import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from .scanner import DiskScanner, format_size
from .analyzer import DiskAnalyzer
from .cleaner import move_to_trash


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """SpaceRadar - 磁盘空间雷达
    
    快速了解磁盘使用情况，发现大文件，获取清理建议。
    """
    pass


@cli.command()
@click.argument("path", default=".", type=str, required=False)
@click.option("-n", "--top", default=20, help="显示前 N 个大文件 (默认: 20)")
@click.option("-s", "--size", default="100MB", help="最小文件大小阈值 (如: 100MB, 1GB)")
def scan(path: str, top: int, size: str):
    """扫描指定路径，分析磁盘使用情况"""
    
    # 解析大小阈值
    min_size = parse_size(size)
    
    # 使用默认路径
    if not path or path == ".":
        path = os.getcwd()
    
    # 验证路径
    if not os.path.exists(path):
        console.print(f"[red]✗ 路径不存在: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[bold cyan]🔍 正在扫描: {os.path.abspath(path)}[/]")
    console.print()
    
    # 创建扫描器
    scanner = DiskScanner(min_file_size=min_size)
    
    # 开始扫描
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]扫描中...", total=None)
            result = scanner.scan(path, progress, task)
        
        console.print()
        
        # 分析结果
        analyzer = DiskAnalyzer(console)
        analyzer.analyze(result, top_n=top)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ 扫描已取消[/yellow]")
        scanner.stop()
        sys.exit(1)


@cli.command()
@click.argument("path", default=".", type=str, required=False)
@click.option("-s", "--size", default="100MB", help="最小文件大小阈值 (如: 100MB, 1GB)")
def largest(path: str, size: str):
    """查看最大的文件"""
    
    min_size = parse_size(size)
    
    if not path or path == ".":
        path = os.getcwd()
    
    if not os.path.exists(path):
        console.print(f"[red]✗ 路径不存在: {path}[/red]")
        sys.exit(1)
    
    scanner = DiskScanner(min_file_size=min_size)
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]扫描中...", total=None)
            result = scanner.scan(path, progress, task)
        
        console.print()
        
        analyzer = DiskAnalyzer(console)
        analyzer._print_largest_files(result, top_n=50)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ 扫描已取消[/yellow]")
        scanner.stop()
        sys.exit(1)


@cli.command()
@click.argument("path", default=".", type=str, required=False)
def suggest(path: str):
    """获取清理建议"""
    
    if not path or path == ".":
        path = os.getcwd()
    
    if not os.path.exists(path):
        console.print(f"[red]✗ 路径不存在: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[bold cyan]🧹 正在分析可清理项目...[/]")
    
    analyzer = DiskAnalyzer(console)
    suggestions = analyzer.generate_cleanup_suggestions(path)
    analyzer.print_cleanup_suggestions(suggestions)


@cli.command()
@click.argument("path", default=".", type=str, required=False)
@click.option("-s", "--size", default="1MB", help="最小文件大小阈值 (默认: 1MB)")
def duplicates(path: str, size: str):
    """查找重复文件"""
    
    min_size = parse_size(size)
    
    if not path or path == ".":
        path = os.getcwd()
    
    if not os.path.exists(path):
        console.print(f"[red]✗ 路径不存在: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[bold cyan]🔍 正在搜索重复文件...[/]")
    console.print("[dim]这可能需要一些时间，请耐心等待...[/dim]\n")
    
    analyzer = DiskAnalyzer(console)
    
    # 进度回调
    count = [0]
    
    def progress_callback(filepath):
        count[0] += 1
        if count[0] % 100 == 0:
            console.print(f"[dim]已检查 {count[0]} 个文件...[/]", end="\r")
    
    duplicates = analyzer.find_duplicates(path, progress_callback)
    
    console.print()
    analyzer.print_duplicates(duplicates)


@cli.command()
@click.argument("path", type=str)
@click.option("-y", "--yes", is_flag=True, help="跳过确认直接删除")
def delete(path: str, yes: bool):
    """将文件或目录移至回收站"""
    
    if not os.path.exists(path):
        console.print(f"[red]✗ 路径不存在: {path}[/red]")
        sys.exit(1)
    
    # 确认删除
    if not yes:
        console.print(f"[yellow]⚠ 确定要将以下项目移至回收站？[/yellow]")
        console.print(f"  {path}\n")
        
        if not click.confirm("继续？"):
            console.print("[yellow]已取消[/yellow]")
            return
    
    # 执行删除
    success, message = move_to_trash(path)
    
    if success:
        console.print(f"[green]✓ {message}[/green]")
    else:
        console.print(f"[red]✗ {message}[/red]")
        sys.exit(1)


def parse_size(size_str: str) -> int:
    """解析大小字符串为字节数
    
    Args:
        size_str: 大小字符串，如 "100MB", "1GB", "500KB"
        
    Returns:
        int: 字节数
    """
    size_str = size_str.upper().strip()
    
    units = {
        "B": 1,
        "KB": 1024,
        "MB": 1024 * 1024,
        "GB": 1024 * 1024 * 1024,
        "TB": 1024 * 1024 * 1024 * 1024,
    }
    
    for unit, multiplier in units.items():
        if size_str.endswith(unit):
            try:
                value = float(size_str[:-len(unit)])
                return int(value * multiplier)
            except ValueError:
                break
    
    # 尝试直接解析为数字（字节）
    try:
        return int(size_str)
    except ValueError:
        pass
    
    # 默认返回 100MB
    return 100 * 1024 * 1024


if __name__ == "__main__":
    cli()
