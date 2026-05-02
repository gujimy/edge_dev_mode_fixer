#!/usr/bin/env python3
"""
Edge 开发者模式警告修复工具
用于修改 Edge Preferences 文件中的 dev_mode_warning_snooze_end_time 字段，
永久抑制开发者模式扩展警告提示。
"""

import json
import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from pathlib import Path


class EdgeDevModeFixer:
    def __init__(self, root):
        self.root = root
        self.root.title("Edge 开发者模式警告修复工具")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 配置按钮样式
        self.style.configure('TButton', padding=5)
        self.style.configure('TLabel', padding=5)
        
        # 主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        
        # 创建界面
        self.create_widgets()
        
        # 初始化状态
        self.pref_path = None
        self.backup_path = None
        self.current_timestamp = None
        
        # 自动检测路径
        self.detect_edge_path()
    
    def create_widgets(self):
        # 标题
        title_label = ttk.Label(
            self.main_frame, 
            text="Edge 开发者模式警告修复工具",
            font=('Helvetica', 16, 'bold')
        )
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # 路径选择
        ttk.Label(self.main_frame, text="Edge Preferences 文件:").grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        self.path_var = tk.StringVar()
        self.path_entry = ttk.Entry(self.main_frame, textvariable=self.path_var, width=50)
        self.path_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(self.main_frame, text="浏览...", command=self.browse_file).grid(
            row=1, column=2, padx=(5, 0), pady=5
        )
        
        # 自动检测按钮
        ttk.Button(self.main_frame, text="自动检测", command=self.detect_edge_path).grid(
            row=2, column=1, sticky=tk.W, pady=5
        )
        
        # 分隔线
        separator = ttk.Separator(self.main_frame, orient='horizontal')
        separator.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        
        # 当前状态显示
        status_frame = ttk.LabelFrame(self.main_frame, text="当前状态", padding="10")
        status_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        status_frame.columnconfigure(1, weight=1)
        
        ttk.Label(status_frame, text="文件状态:").grid(row=0, column=0, sticky=tk.W)
        self.file_status_var = tk.StringVar(value="未检测")
        ttk.Label(status_frame, textvariable=self.file_status_var).grid(
            row=0, column=1, sticky=tk.W
        )
        
        ttk.Label(status_frame, text="当前时间戳:").grid(row=1, column=0, sticky=tk.W)
        self.timestamp_var = tk.StringVar(value="未读取")
        ttk.Label(status_frame, textvariable=self.timestamp_var).grid(
            row=1, column=1, sticky=tk.W
        )
        
        ttk.Label(status_frame, text="过期日期:").grid(row=2, column=0, sticky=tk.W)
        self.expire_date_var = tk.StringVar(value="未计算")
        ttk.Label(status_frame, textvariable=self.expire_date_var).grid(
            row=2, column=1, sticky=tk.W
        )
        
        ttk.Label(status_frame, text="警告状态:").grid(row=3, column=0, sticky=tk.W)
        self.warning_status_var = tk.StringVar(value="未知")
        self.warning_status_label = ttk.Label(status_frame, textvariable=self.warning_status_var)
        self.warning_status_label.grid(row=3, column=1, sticky=tk.W)
        
        # 操作按钮
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=20)
        
        ttk.Button(
            button_frame, 
            text="检测状态", 
            command=self.check_status
        ).grid(row=0, column=0, padx=5)
        
        ttk.Button(
            button_frame, 
            text="一键修复", 
            command=self.fix_warning,
            style='Accent.TButton'
        ).grid(row=0, column=1, padx=5)
        
        ttk.Button(
            button_frame, 
            text="备份文件", 
            command=self.backup_file
        ).grid(row=0, column=2, padx=5)
        
        ttk.Button(
            button_frame, 
            text="恢复备份", 
            command=self.restore_backup
        ).grid(row=0, column=3, padx=5)
        
        # 时间设置
        time_frame = ttk.LabelFrame(self.main_frame, text="自定义时间设置", padding="10")
        time_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        time_frame.columnconfigure(1, weight=1)
        
        ttk.Label(time_frame, text="延迟年数:").grid(row=0, column=0, sticky=tk.W)
        self.years_var = tk.StringVar(value="100")
        years_spinbox = ttk.Spinbox(
            time_frame, 
            from_=1, 
            to=1000, 
            textvariable=self.years_var,
            width=10
        )
        years_spinbox.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        ttk.Button(
            time_frame, 
            text="应用自定义时间", 
            command=self.apply_custom_time
        ).grid(row=0, column=2, padx=10)
        
        # 日志区域
        log_frame = ttk.LabelFrame(self.main_frame, text="操作日志", padding="10")
        log_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.main_frame.rowconfigure(7, weight=1)
        
        self.log_text = tk.Text(log_frame, height=8, width=70, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        # 清空日志按钮
        ttk.Button(log_frame, text="清空日志", command=self.clear_log).grid(
            row=1, column=0, sticky=tk.W, pady=(5, 0)
        )
    
    def log(self, message):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
    
    def detect_edge_path(self):
        """自动检测 Edge Preferences 文件路径"""
        try:
            # 尝试常见的 Edge 用户数据路径
            possible_paths = [
                Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'Edge' / 'User Data' / 'Default' / 'Preferences',
                Path(os.environ.get('APPDATA', '')) / 'Microsoft' / 'Edge' / 'User Data' / 'Default' / 'Preferences',
                Path.home() / 'AppData' / 'Local' / 'Microsoft' / 'Edge' / 'User Data' / 'Default' / 'Preferences',
            ]
            
            for path in possible_paths:
                if path.exists():
                    self.path_var.set(str(path))
                    self.log(f"自动检测到 Edge Preferences 文件: {path}")
                    self.pref_path = path
                    self.check_status()
                    return
            
            self.log("未找到 Edge Preferences 文件，请手动选择")
            self.file_status_var.set("未找到")
            
        except Exception as e:
            self.log(f"自动检测失败: {str(e)}")
    
    def browse_file(self):
        """手动选择文件"""
        file_path = filedialog.askopenfilename(
            title="选择 Edge Preferences 文件",
            filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")],
            initialdir=Path.home() / 'AppData' / 'Local' / 'Microsoft' / 'Edge' / 'User Data' / 'Default'
        )
        
        if file_path:
            self.path_var.set(file_path)
            self.pref_path = Path(file_path)
            self.log(f"已选择文件: {file_path}")
            self.check_status()
    
    def check_status(self):
        """检查当前状态"""
        if not self.pref_path:
            self.log("请先选择或检测 Preferences 文件")
            return
        
        try:
            if not self.pref_path.exists():
                self.file_status_var.set("文件不存在")
                self.log("错误: 文件不存在")
                return
            
            self.file_status_var.set("文件存在")
            
            # 读取文件内容
            with open(self.pref_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找 dev_mode_warning_snooze_end_time
            import re
            match = re.search(r'"dev_mode_warning_snooze_end_time":"(\d+)"', content)
            
            if match:
                timestamp = int(match.group(1))
                self.current_timestamp = timestamp
                self.timestamp_var.set(str(timestamp))
                
                # 计算过期日期
                chrome_epoch = datetime(1601, 1, 1)
                expire_date = chrome_epoch + timedelta(microseconds=timestamp)
                self.expire_date_var.set(expire_date.strftime("%Y-%m-%d %H:%M:%S"))
                
                # 判断警告状态
                now = datetime.now()
                if expire_date > now:
                    self.warning_status_var.set("已抑制 (未来日期)")
                    self.warning_status_label.configure(foreground='green')
                    self.log(f"警告已抑制，过期时间: {expire_date}")
                else:
                    self.warning_status_var.set("会弹出警告 (已过期)")
                    self.warning_status_label.configure(foreground='red')
                    self.log(f"警告会弹出，已过期: {expire_date}")
            else:
                self.timestamp_var.set("未找到字段")
                self.expire_date_var.set("未找到字段")
                self.warning_status_var.set("未知")
                self.log("未找到 dev_mode_warning_snooze_end_time 字段")
            
        except Exception as e:
            self.log(f"检查状态失败: {str(e)}")
            self.file_status_var.set(f"读取失败: {str(e)}")
    
    def backup_file(self):
        """备份文件"""
        if not self.pref_path:
            self.log("请先选择或检测 Preferences 文件")
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.backup_path = self.pref_path.parent / f"Preferences_backup_{timestamp}.json"
            
            shutil.copy2(self.pref_path, self.backup_path)
            self.log(f"备份成功: {self.backup_path}")
            messagebox.showinfo("备份成功", f"文件已备份到:\n{self.backup_path}")
            
        except Exception as e:
            self.log(f"备份失败: {str(e)}")
            messagebox.showerror("备份失败", f"备份文件失败:\n{str(e)}")
    
    def restore_backup(self):
        """恢复备份"""
        if not self.backup_path or not self.backup_path.exists():
            # 让用户选择备份文件
            file_path = filedialog.askopenfilename(
                title="选择备份文件",
                filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")],
                initialdir=self.pref_path.parent if self.pref_path else Path.home()
            )
            
            if not file_path:
                return
            
            self.backup_path = Path(file_path)
        
        try:
            if not self.backup_path.exists():
                self.log("备份文件不存在")
                messagebox.showerror("恢复失败", "备份文件不存在")
                return
            
            # 确认恢复
            if not messagebox.askyesno("确认恢复", f"确定要从备份恢复吗?\n\n备份文件: {self.backup_path}\n目标文件: {self.pref_path}"):
                return
            
            shutil.copy2(self.backup_path, self.pref_path)
            self.log(f"恢复成功: {self.backup_path} -> {self.pref_path}")
            messagebox.showinfo("恢复成功", "文件已从备份恢复")
            
            # 重新检查状态
            self.check_status()
            
        except Exception as e:
            self.log(f"恢复失败: {str(e)}")
            messagebox.showerror("恢复失败", f"恢复文件失败:\n{str(e)}")
    
    def calculate_future_timestamp(self, years):
        """计算未来时间戳"""
        now = datetime.now()
        future_date = now + timedelta(days=years * 365.25)
        chrome_epoch = datetime(1601, 1, 1)
        microseconds = int((future_date - chrome_epoch).total_seconds() * 1_000_000)
        return microseconds, future_date
    
    def fix_warning(self):
        """一键修复警告"""
        if not self.pref_path:
            self.log("请先选择或检测 Preferences 文件")
            return
        
        try:
            # 先备份
            self.backup_file()
            
            # 计算 100 年后的时间戳
            future_timestamp, future_date = self.calculate_future_timestamp(100)
            
            # 读取文件内容
            with open(self.pref_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 替换时间戳
            import re
            old_pattern = r'"dev_mode_warning_snooze_end_time":"(\d+)"'
            new_value = f'"dev_mode_warning_snooze_end_time":"{future_timestamp}"'
            
            new_content, count = re.subn(old_pattern, new_value, content)
            
            if count == 0:
                # 如果没找到，可能是格式不同，尝试其他格式
                old_pattern = r'"dev_mode_warning_snooze_end_time":(\d+)'
                new_value = f'"dev_mode_warning_snooze_end_time":"{future_timestamp}"'
                new_content, count = re.subn(old_pattern, new_value, content)
            
            if count > 0:
                # 写入修改后的内容
                with open(self.pref_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                self.log(f"修改成功!")
                self.log(f"新时间戳: {future_timestamp}")
                self.log(f"新过期日期: {future_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                messagebox.showinfo(
                    "修复成功", 
                    f"警告已修复!\n\n新过期日期: {future_date.strftime('%Y-%m-%d')}\n\n"
                    f"下次启动 Edge 时，开发者模式警告将不再出现。"
                )
                
                # 重新检查状态
                self.check_status()
            else:
                self.log("未找到 dev_mode_warning_snooze_end_time 字段")
                messagebox.showerror("修复失败", "未找到 dev_mode_warning_snooze_end_time 字段")
            
        except Exception as e:
            self.log(f"修复失败: {str(e)}")
            messagebox.showerror("修复失败", f"修改文件失败:\n{str(e)}")
    
    def apply_custom_time(self):
        """应用自定义时间"""
        try:
            years = int(self.years_var.get())
            if years < 1 or years > 1000:
                messagebox.showerror("错误", "年数必须在 1-1000 之间")
                return
            
            if not self.pref_path:
                self.log("请先选择或检测 Preferences 文件")
                return
            
            # 先备份
            self.backup_file()
            
            # 计算指定年数后的时间戳
            future_timestamp, future_date = self.calculate_future_timestamp(years)
            
            # 读取文件内容
            with open(self.pref_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 替换时间戳
            import re
            old_pattern = r'"dev_mode_warning_snooze_end_time":"(\d+)"'
            new_value = f'"dev_mode_warning_snooze_end_time":"{future_timestamp}"'
            
            new_content, count = re.subn(old_pattern, new_value, content)
            
            if count > 0:
                # 写入修改后的内容
                with open(self.pref_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                self.log(f"自定义时间修改成功!")
                self.log(f"延迟: {years} 年")
                self.log(f"新时间戳: {future_timestamp}")
                self.log(f"新过期日期: {future_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                messagebox.showinfo(
                    "修改成功", 
                    f"自定义时间已应用!\n\n延迟: {years} 年\n新过期日期: {future_date.strftime('%Y-%m-%d')}"
                )
                
                # 重新检查状态
                self.check_status()
            else:
                self.log("未找到 dev_mode_warning_snooze_end_time 字段")
                messagebox.showerror("修改失败", "未找到 dev_mode_warning_snooze_end_time 字段")
            
        except ValueError:
            messagebox.showerror("错误", "请输入有效的年数")
        except Exception as e:
            self.log(f"修改失败: {str(e)}")
            messagebox.showerror("修改失败", f"修改文件失败:\n{str(e)}")


def main():
    root = tk.Tk()
    app = EdgeDevModeFixer(root)
    root.mainloop()


if __name__ == "__main__":
    main()