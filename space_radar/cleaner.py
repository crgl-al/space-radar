"""安全删除模块

负责将文件/目录移至回收站（而非永久删除）。
"""

import os
import sys
from typing import Optional

# Windows: 使用 Shell32 COM 对象
if sys.platform == "win32":
    import pythoncom
    from win32com.client import Dispatch


class SafeDeleter:
    """安全删除器 - 将文件移至回收站"""
    
    def __init__(self):
        self._shell = None
        if sys.platform == "win32":
            try:
                pythoncom.CoInitialize()
                self._shell = Dispatch("Shell.Application")
            except Exception:
                pass
    
    def delete(self, path: str) -> tuple[bool, str]:
        """将文件或目录移至回收站
        
        Args:
            path: 文件或目录路径
            
        Returns:
            tuple[bool, str]: (是否成功, 消息)
        """
        if not os.path.exists(path):
            return False, "路径不存在"
        
        if sys.platform == "win32":
            return self._delete_windows(path)
        else:
            # Linux/macOS: 使用 gio trash
            return self._delete_unix(path)
    
    def _delete_windows(self, path: str) -> tuple[bool, str]:
        """Windows: 使用 Shell API 移至回收站"""
        try:
            if self._shell is None:
                return False, "无法初始化 Shell 对象"
            
            # 获取父目录和项目名称
            parent = os.path.dirname(path)
            name = os.path.basename(path)
            
            # 转换为长路径格式
            abspath = os.path.abspath(path)
            
            # 使用 Shell.Namespace
            folder = self._shell.Namespace(parent)
            item = folder.ParseName(name)
            
            if item:
                # 执行删除操作 (0x8000 = FOF_ALLOWUNDO = 移至回收站)
                item.InvokeVerb("delete")
                return True, f"已移至回收站: {path}"
            else:
                return False, "无法找到文件"
                
        except Exception as e:
            return False, f"删除失败: {str(e)}"
    
    def _delete_unix(self, path: str) -> tuple[bool, str]:
        """Unix: 使用 gio trash"""
        import subprocess
        
        try:
            result = subprocess.run(
                ["gio", "trash", path],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return True, f"已移至回收站: {path}"
            else:
                return False, f"删除失败: {result.stderr}"
                
        except FileNotFoundError:
            # gio 不存在，尝试使用 trash-cli
            try:
                result = subprocess.run(
                    ["trash-put", path],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    return True, f"已移至回收站: {path}"
                else:
                    return False, f"删除失败: {result.stderr}"
                    
            except FileNotFoundError:
                return False, "未找到回收站工具 (gio 或 trash-cli)"
        
        except Exception as e:
            return False, f"删除失败: {str(e)}"
    
    def __del__(self):
        """清理 COM 对象"""
        if sys.platform == "win32":
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass


def move_to_trash(path: str) -> tuple[bool, str]:
    """便捷函数：将文件移至回收站
    
    Args:
        path: 文件或目录路径
        
    Returns:
        tuple[bool, str]: (是否成功, 消息)
    """
    deleter = SafeDeleter()
    return deleter.delete(path)
