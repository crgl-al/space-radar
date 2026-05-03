"""SpaceRadar 命令行界面 - 面向科技小白

磁盘空间雷达 - 帮你找出占用空间的大文件，释放磁盘空间。
"""

import os
import sys
import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from .scanner import DiskScanner, format_size
from .analyzer import DiskAnalyzer
from .cleaner import move_to_trash


console = Console()


def interactive_menu():
    """显示交互式主菜单"""
    
    while True:
        console.print()
        console.print(Panel(
            "[bold cyan]SpaceRadar 磁盘空间雷达[/bold cyan]\n\n"
            "帮你找出占用空间的大文件，释放磁盘空间",
            title="🚀 欢迎使用",
            border_style="cyan"
        ))
        console.print()
        console.print("  1. 🔍 扫描磁盘，看看哪里占空间")
        console.print("  2. 📁 找出最大的文件")
        console.print("  3. 🔁 查找重复文件（释放更多空间）")
        console.print("  4. 🧹 一键清理建议")
        console.print("  5. ❌ 退出")
        console.print()
        
        choice = Prompt.ask("请选择 (1-5)", choices=["1", "2", "3", "4", "5"], default="1")
        
        if choice == "1":
            menu_scan()
        elif choice == "2":
            menu_largest()
        elif choice == "3":
            menu_duplicates()
        elif choice == "4":
            menu_cleanup()
        elif choice == "5":
            console.print("[cyan]👋 再见！[/cyan]")
            sys.exit(0)


def menu_scan():
    """菜单：扫描磁盘"""
    console.print()
    console.print(Panel(
        "我来帮你看看哪个文件夹占的空间最多",
        title="🔍 扫描磁盘"
    ))
    
    # 获取要扫描的路径
    default_path = os.path.expanduser("~")
    console.print(f"\n默认扫描你的用户文件夹: [cyan]{default_path}[/cyan]")
    console.print("如果你想扫描其他位置，请输入完整路径（直接回车使用默认）:")
    
    path = Prompt.ask("扫描位置", default=default_path)
    
    # 验证路径
    if not os.path.exists(path):
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        console.print("[yellow]请检查一下路径是否正确[/yellow]")
        return
    
    console.print(f"\n[cyan]🔍 开始扫描: {path}[/cyan]")
    console.print("[dim]（扫描可能需要几分钟，请耐心等待...）[/dim]\n")
    
    # 创建扫描器
    scanner = DiskScanner(min_file_size=50 * 1024 * 1024)  # 默认 50MB
    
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
        
        # 显示结果
        analyzer = DiskAnalyzer(console)
        
        # 显示摘要
        console.print(Panel(
            f"[bold]扫描完成！[/bold]\n\n"
            f"一共扫描了 [cyan]{result.total_files:,}[/cyan] 个文件，[cyan]{result.total_dirs:,}[/cyan] 个文件夹\n"
            f"总共占用空间: [cyan]{format_size(result.total_size)}[/cyan]",
            title="📊 扫描结果"
        ))
        console.print()
        
        # 显示最大的文件
        analyzer._print_largest_files(result, top_n=10)
        
        console.print("\n[dim]按回车返回主菜单...[/dim]")
        input()
                
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ 扫描已取消[/yellow]")
        scanner.stop()


def menu_largest():
    """菜单：找出最大的文件"""
    console.print()
    console.print(Panel(
        "我来帮你找出占用空间最大的文件",
        title="📁 查找大文件"
    ))
    
    default_path = os.path.expanduser("~")
    console.print(f"\n默认查找你的用户文件夹: [cyan]{default_path}[/cyan]")
    console.print("（直接回车使用默认，或输入其他路径）:")
    
    path = Prompt.ask("查找位置", default=default_path)
    
    if not os.path.exists(path):
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        return
    
    # 询问最小文件大小
    console.print("\n[dim]提示：默认查找大于 100MB 的文件[/dim]")
    size_input = Prompt.ask("最小文件大小（如: 100MB, 500MB, 1GB）", default="100MB")
    min_size = parse_size(size_input)
    
    console.print(f"\n[cyan]🔍 开始查找大文件...[/cyan]\n")
    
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
        
        if not result.largest_files:
            console.print(f"[yellow]😊 没找到大于 {size_input} 的文件，你的磁盘还挺干净的！[/yellow]")
        else:
            console.print(Panel(
                f"找到 [cyan]{len(result.largest_files)}[/cyan] 个大于 {size_input} 的文件",
                title="📁 大文件列表"
            ))
            console.print()
            analyzer._print_largest_files(result, top_n=20)
            
            # 询问是否删除
            console.print()
            if Confirm.ask("是否要删除某个文件？（可以进回收站找回）"):
                delete_file_interactive(result.largest_files[:20])
        
        console.print("\n[dim]按回车返回主菜单...[/dim]")
        input()
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ 已取消[/yellow]")
        scanner.stop()


def menu_duplicates():
    """菜单：查找重复文件"""
    console.print()
    console.print(Panel(
        "我来帮你找出内容一模一样的文件（比如你不小心复制了多份）",
        title="🔁 查找重复文件"
    ))
    
    default_path = os.path.expanduser("~")
    console.print(f"\n默认查找你的用户文件夹: [cyan]{default_path}[/cyan]")
    console.print("（直接回车使用默认，或输入其他路径）:")
    
    path = Prompt.ask("查找位置", default=default_path)
    
    if not os.path.exists(path):
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        return
    
    console.print(f"\n[cyan]🔁 开始查找重复文件...[/cyan]")
    console.print("[dim]（这可能需要一些时间，请耐心等待...）[/dim]\n")
    
    analyzer = DiskAnalyzer(console)
    
    count = [0]
    
    def progress_callback(filepath):
        count[0] += 1
        if count[0] % 100 == 0:
            console.print(f"[dim]已检查 {count[0]} 个文件...[/]", end="\r")
    
    try:
        duplicates = analyzer.find_duplicates(path, progress_callback)
        
        console.print()
        analyzer.print_duplicates(duplicates)
        
        if duplicates:
            total_wasted = sum(g.wasted_space for g in duplicates)
            console.print(f"\n[green]💡 如果删除重复文件，你可以释放 {format_size(total_wasted)} 的空间！[/green]")
            
            if Confirm.ask("\n是否要删除重复文件？（每个组会保留一份）"):
                delete_duplicates_interactive(duplicates)
        
        console.print("\n[dim]按回车返回主菜单...[/dim]")
        input()
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ 已取消[/yellow]")


def menu_cleanup():
    """菜单：一键清理建议"""
    console.print()
    console.print(Panel(
        "我来帮你找出可以清理的文件，比如：\n"
        "• 安装缓存\n"
        "• 临时文件\n"
        "• 重复下载的文件",
        title="🧹 一键清理"
    ))
    
    default_path = os.path.expanduser("~")
    console.print(f"\n默认分析你的用户文件夹: [cyan]{default_path}[/cyan]")
    console.print("（直接回车使用默认，或输入其他路径）:")
    
    path = Prompt.ask("分析位置", default=default_path)
    
    if not os.path.exists(path):
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        return
    
    console.print(f"\n[cyan]🧹 开始分析可清理的文件...[/cyan]\n")
    
    analyzer = DiskAnalyzer(console)
    suggestions = analyzer.generate_cleanup_suggestions(path)
    
    console.print()
    analyzer.print_cleanup_suggestions(suggestions)
    
    if suggestions:
        total_size = sum(s.size for s in suggestions)
        console.print(f"\n[green]💡 如果清理这些项目，你可以释放 {format_size(total_size)} 的空间！[/green]")
        
        if Confirm.ask("\n是否要清理这些文件？（删除后可以在回收站找回）"):
            delete_suggestions_interactive(suggestions)
    
    console.print("\n[dim]按回车返回主菜单...[/dim]")
    input()


def delete_file_interactive(files: list):
    """交互式删除文件"""
    while True:
        console.print("\n请输入要删除的文件序号（输入 0 取消）:")
        try:
            idx = int(Prompt.ask("序号"))
            if idx == 0:
                console.print("[yellow]已取消[/yellow]")
                return
            
            if 1 <= idx <= len(files):
                filepath = files[idx - 1].path
                file_size = files[idx - 1].size
                
                console.print(f"\n[cyan]文件路径:[/cyan] {filepath}")
                console.print(f"[cyan]文件大小:[/cyan] {format_size(file_size)}")
                console.print("\n[dim]提示：删除后可以在回收站找回[/dim]\n")
                
                if Confirm.ask("确定要删除这个文件吗？"):
                    success, message = move_to_trash(filepath)
                    if success:
                        console.print(f"[green]✓ {message}[/green]")
                    else:
                        console.print(f"[red]❌ {message}[/red]")
                    return
                else:
                    console.print("[yellow]已取消[/yellow]")
                    return
            else:
                console.print(f"[red]❌ 请输入 1-{len(files)} 之间的数字[/red]")
        except ValueError:
            console.print("[red]❌ 请输入数字[/red]")


def delete_duplicates_interactive(duplicates: list):
    """交互式删除重复文件"""
    console.print("\n[dim]提示：每个重复组会保留第一份文件，其余删除[/dim]\n")
    
    deleted_count = 0
    for i, group in enumerate(duplicates, 1):
        if len(group.files) <= 1:
            continue
        
        console.print(f"[yellow]组 {i}:[/yellow] 浪费空间 {format_size(group.wasted_space)}")
        console.print(f"  [green]保留:[/green] {group.files[0]}")
        
        for filepath in group.files[1:]:
            console.print(f"  [dim]可删除:[/dim] {filepath}")
        
        console.print()
        if Confirm.ask(f"删除组 {i} 的重复文件？（保留第一份）"):
            for filepath in group.files[1:]:
                success, message = move_to_trash(filepath)
                if success:
                    deleted_count += 1
                    console.print(f"  [green]✓ 已删除: {os.path.basename(filepath)}[/green]")
                else:
                    console.print(f"  [red]❌ 删除失败: {message}[/red]")
        
        console.print()
    
    console.print(f"[green]✓ 共删除 {deleted_count} 个重复文件[/green]")


def delete_suggestions_interactive(suggestions: list):
    """交互式清理建议"""
    
    # 让用户选择要删除的项目
    console.print("\n请输入要删除的项目序号（多个用空格分隔，输入 0 全部删除）:")
    
    try:
        input_str = Prompt.ask("序号")
        
        if input_str.strip() == "0":
            indices = list(range(len(suggestions)))
        else:
            indices = [int(x) - 1 for x in input_str.split()]
        
        deleted_count = 0
        total_size = 0
        
        for idx in indices:
            if 0 <= idx < len(suggestions):
                suggestion = suggestions[idx]
                
                console.print(f"\n[cyan]删除:[/cyan] {suggestion.path}")
                console.print(f"[cyan]大小:[/cyan] {format_size(suggestion.size)}")
                
                if Confirm.ask("确定删除？"):
                    success, message = move_to_trash(suggestion.path)
                    if success:
                        deleted_count += 1
                        total_size += suggestion.size
                        console.print(f"[green]✓ {message}[/green]")
                    else:
                        console.print(f"[red]❌ {message}[/red]")
        
        console.print(f"\n[green]✓ 共删除 {deleted_count} 个项目，释放空间 {format_size(total_size)}[/green]")
        
    except ValueError:
        console.print("[red]❌ 输入格式不正确[/red]")


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """SpaceRadar - 磁盘空间雷达
    
    帮你找出占用空间的大文件，释放磁盘空间。
    """
    if ctx.invoked_subcommand is None:
        # 没有子命令，显示交互式菜单
        interactive_menu()


@cli.command()
@click.argument("path", default=".", type=str, required=False)
@click.option("-n", "--top", default=20, help="显示前 N 个大文件 (默认: 20)")
@click.option("-s", "--size", default="100MB", help="最小文件大小阈值 (如: 100MB, 1GB)")
def scan(path: str, top: int, size: str):
    """扫描指定路径，分析磁盘使用情况"""
    
    min_size = parse_size(size)
    if not path or path == ".":
        path = os.getcwd()
    
    if not os.path.exists(path):
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[cyan]🔍 正在扫描: {os.path.abspath(path)}[/cyan]")
    console.print()
    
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
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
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
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[cyan]🧹 正在分析可清理项目...[/cyan]")
    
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
        console.print(f"[red]❌ 找不到这个位置: {path}[/red]")
        sys.exit(1)
    
    console.print(f"[cyan]🔍 正在搜索重复文件...[/cyan]")
    console.print("[dim]这可能需要一些时间，请耐心等待...[/dim]\n")
    
    analyzer = DiskAnalyzer(console)
    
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
        console.print(f"[red]❌ 找不到这个文件: {path}[/red]")
        sys.exit(1)
    
    if not yes:
        console.print(f"[yellow]⚠ 确定要将以下项目移至回收站吗？[/yellow]")
        console.print(f"  {path}\n")
        
        if not click.confirm("继续？"):
            console.print("[yellow]已取消[/yellow]")
            return
    
    success, message = move_to_trash(path)
    
    if success:
        console.print(f"[green]✓ {message}[/green]")
    else:
        console.print(f"[red]❌ {message}[/red]")
        sys.exit(1)


def parse_size(size_str: str) -> int:
    """解析大小字符串为字节数"""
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
    
    try:
        return int(size_str)
    except ValueError:
        pass
    
    return 100 * 1024 * 1024  # 默认 100MB


if __name__ == "__main__":
    cli()
