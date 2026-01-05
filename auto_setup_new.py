import json
import os
import subprocess
import time
import datetime
import threading
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

# 程序版本信息
VERSION = "v2.1.3"

class XTCSetupGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f"XTC Setup - {VERSION}")
        self.root.geometry("900x600")
        self.root.resizable(True, True)
        
        # 设置主题
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # 全局变量
        self.log_content = []
        self.detailed_log_content = []  # 详细日志内容
        self.log_lock = threading.Lock()
        self.is_installing = False
        self.thread_count = tk.IntVar(value=4)  # 默认4线程
        self.installed_count = tk.IntVar(value=0)
        self.total_software = 0
        self.config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_internal', 'local_software_config.json')
        # 设置详细日志文件路径：桌面的running文件
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
        self.log_file = ""
        self.detailed_log_file = os.path.join(desktop_path, "running.log")
        
        # 安装设置
        self.selected_software = []
        self.install_path = tk.StringVar(value="C:\\Program Files")
        self.silent_install = tk.BooleanVar(value=True)
        self.disable_startup = tk.BooleanVar(value=True)
        # 系统设置
        self.disable_auto_update = tk.BooleanVar(value=False)
        self.keep_screen_on = tk.BooleanVar(value=False)
        
        # 软件列表数据
        self.software_data = []
        
        # 创建界面
        self.create_widgets()
        
        # 初始化检查
        self.initialize_check()
    
    def create_widgets(self):
        """创建GUI界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="XTC Setup - 自动装机程序", font=("SimHei", 16, "bold"))
        title_label.pack(pady=10)
        
        # 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="安装配置", padding="10")
        config_frame.pack(fill=tk.X, pady=5)
        
        # 设置按钮
        settings_button = ttk.Button(config_frame, text="设置", command=self.open_settings, width=15)
        settings_button.pack(pady=10)
        
        # 线程数配置
        thread_frame = ttk.Frame(config_frame)
        thread_frame.pack(fill=tk.X, pady=5)
        
        thread_label = ttk.Label(thread_frame, text="线程数:", width=10)
        thread_label.pack(side=tk.LEFT, padx=5)
        
        thread_entry = ttk.Entry(thread_frame, textvariable=self.thread_count, width=10)
        thread_entry.pack(side=tk.LEFT, padx=5)
        
        thread_hint = ttk.Label(thread_frame, text="(1-10)", font=("Arial", 8))
        thread_hint.pack(side=tk.LEFT, padx=5)
        
        # 当前设置显示
        settings_info = ttk.Label(config_frame, text="点击'设置'按钮配置安装选项")
        settings_info.pack(pady=5)
        
        # 开始安装按钮
        button_frame = ttk.Frame(config_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        start_button = ttk.Button(button_frame, text="开始安装", command=self.start_installation, width=15)
        start_button.pack(side=tk.LEFT, padx=5)
        
        # 刷新配置按钮
        refresh_button = ttk.Button(button_frame, text="刷新配置", command=self.refresh_config, width=15)
        refresh_button.pack(side=tk.LEFT, padx=5)
        
        # 查看日志按钮
        log_button = ttk.Button(button_frame, text="查看日志", command=self.open_log_folder, width=15)
        log_button.pack(side=tk.LEFT, padx=5)
        
        # 进度区域
        progress_frame = ttk.LabelFrame(main_frame, text="安装进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=5)
        
        # 进度条
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 已安装/总数
        self.status_label = ttk.Label(progress_frame, text="已安装: 0 / 0")
        self.status_label.pack(pady=5)
        
        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="安装日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, font=("Consolas", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 初始日志
        self.add_log("===== XTC Setup ====-")
        self.add_log(f"程序版本: {VERSION}")
        self.add_log("程序已启动，等待用户配置...")
    
    def open_settings(self):
        """打开设置窗口"""
        # 创建设置窗口
        settings_window = tk.Toplevel(self.root)
        settings_window.title("安装设置")
        settings_window.geometry("800x600")
        settings_window.resizable(True, True)
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # 创建Notebook组件，实现多级标签页
        notebook = ttk.Notebook(settings_window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 1. 安装包管理标签页
        package_frame = ttk.Frame(notebook)
        notebook.add(package_frame, text="安装包管理")
        
        # 安装包管理标签页内容
        package_canvas = tk.Canvas(package_frame)
        package_scrollbar = ttk.Scrollbar(package_frame, orient="vertical", command=package_canvas.yview)
        package_inner_frame = ttk.Frame(package_canvas)
        
        package_inner_frame.bind(
            "<Configure>",
            lambda e: package_canvas.configure(scrollregion=package_canvas.bbox("all"))
        )
        
        package_canvas.create_window((0, 0), window=package_inner_frame, anchor="nw")
        package_canvas.configure(yscrollcommand=package_scrollbar.set)
        
        package_canvas.pack(side="left", fill="both", expand=True)
        package_scrollbar.pack(side="right", fill="y")
        
        # 安装包路径选择区域
        package_path_frame = ttk.LabelFrame(package_inner_frame, text="安装包路径设置", padding="10")
        package_path_frame.pack(fill=tk.X, pady=5)
        
        path_input_frame = ttk.Frame(package_path_frame)
        path_input_frame.pack(fill=tk.X, pady=5)
        
        # 路径输入框 - 确保每次打开设置窗口时保留之前的路径
        if not hasattr(self, 'package_path_var'):
            self.package_path_var = tk.StringVar(value="")
        path_label = ttk.Label(path_input_frame, text="安装包路径:", width=10)
        path_label.pack(side=tk.LEFT, padx=5)
        
        path_entry = ttk.Entry(path_input_frame, textvariable=self.package_path_var, width=40)
        path_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 浏览按钮
        browse_btn = ttk.Button(path_input_frame, text="浏览", command=self.browse_package_path, width=8)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        # 确定按钮（原刷新按钮）
        confirm_btn = ttk.Button(path_input_frame, text="确定", command=self.refresh_package_list, width=8)
        confirm_btn.pack(side=tk.LEFT, padx=5)
        
        # 软件选择区域
        software_frame = ttk.LabelFrame(package_inner_frame, text="选择要安装的软件", padding="10")
        software_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 使用Treeview替代Listbox，支持复选框和更多列
        columns = ("select", "name", "startup")
        
        # 创建内部框架，用于容纳Treeview和按钮
        tree_container = ttk.Frame(software_frame)
        tree_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.software_tree = ttk.Treeview(tree_container, columns=columns, show="headings", height=20)
        
        # 设置列标题和宽度
        self.software_tree.heading("select", text="选择")
        self.software_tree.column("select", width=50, anchor="center")
        self.software_tree.heading("name", text="软件名称")
        self.software_tree.column("name", width=300, anchor="w")
        self.software_tree.heading("startup", text="开机自启动")
        self.software_tree.column("startup", width=100, anchor="center")
        
        # 添加滚动条
        software_scrollbar = ttk.Scrollbar(software_frame, orient=tk.VERTICAL, command=self.software_tree.yview)
        software_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.software_tree.config(yscrollcommand=software_scrollbar.set)
        
        # 复选框变量字典，用于存储每个软件的选择状态和开机自启动状态
        self.software_vars = {}
        
        # 绑定Treeview事件
        def on_tree_select(event):
            # 切换选择状态
            item = self.software_tree.selection()[0]
            software_id = int(item)
            selected = self.software_vars[software_id]["selected"].get()
            self.software_vars[software_id]["selected"].set(not selected)
            self.update_tree_item(software_id)
        
        def on_startup_toggle(event):
            # 切换开机自启动状态
            item = self.software_tree.identify_row(event.y)
            if item:
                software_id = int(item)
                startup = self.software_vars[software_id]["startup"].get()
                self.software_vars[software_id]["startup"].set(not startup)
                self.update_tree_item(software_id)
        
        self.software_tree.bind("<<TreeviewSelect>>", on_tree_select)
        self.software_tree.bind("<Button-1>", lambda e: on_startup_toggle(e) if self.software_tree.identify_column(e.x) == "#3" else None)
        
        self.software_tree.pack(fill=tk.BOTH, expand=True, padx=5)
        
        # 全选/取消全选按钮 - 移到软件选择区域内，位于Treeview下方
        button_frame = ttk.Frame(tree_container)
        button_frame.pack(fill=tk.X, pady=5, padx=5)
        
        select_all_btn = ttk.Button(button_frame, text="全选", command=self.select_all_software, width=10)
        select_all_btn.pack(side=tk.LEFT, padx=5)
        
        deselect_all_btn = ttk.Button(button_frame, text="取消全选", command=self.deselect_all_software, width=10)
        deselect_all_btn.pack(side=tk.LEFT, padx=5)
        
        # 填充软件列表
        self.load_software_list()
        
        # 2. Office设置标签页
        office_frame = ttk.Frame(notebook)
        notebook.add(office_frame, text="Office设置")
        
        # Office设置标签页内容
        office_canvas = tk.Canvas(office_frame)
        office_scrollbar = ttk.Scrollbar(office_frame, orient="vertical", command=office_canvas.yview)
        office_inner_frame = ttk.Frame(office_canvas)
        
        office_inner_frame.bind(
            "<Configure>",
            lambda e: office_canvas.configure(scrollregion=office_canvas.bbox("all"))
        )
        
        office_canvas.create_window((0, 0), window=office_inner_frame, anchor="nw")
        office_canvas.configure(yscrollcommand=office_scrollbar.set)
        
        office_canvas.pack(side="left", fill="both", expand=True)
        office_scrollbar.pack(side="right", fill="y")
        
        # Office安装包位置设置
        office_setup_frame = ttk.LabelFrame(office_inner_frame, text="Office安装设置", padding="20")
        office_setup_frame.pack(fill=tk.X, pady=10)
        
        office_path_frame = ttk.Frame(office_setup_frame)
        office_path_frame.pack(fill=tk.X, pady=10)
        
        office_label = ttk.Label(office_path_frame, text="Office路径:", width=10)
        office_label.pack(side=tk.LEFT, padx=5)
        
        # Office路径变量 - 确保每次打开设置窗口时保留之前的路径
        if not hasattr(self, 'office_path_var'):
            self.office_path_var = tk.StringVar(value="")
        
        self.office_path_entry = ttk.Entry(office_path_frame, textvariable=self.office_path_var, width=50)
        self.office_path_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 浏览按钮
        office_browse_btn = ttk.Button(office_path_frame, text="浏览", command=self.browse_office_path, width=10)
        office_browse_btn.pack(side=tk.LEFT, padx=5)
        
        # 确定按钮
        office_confirm_btn = ttk.Button(office_path_frame, text="确定", command=self.confirm_office_path, width=10)
        office_confirm_btn.pack(side=tk.LEFT, padx=5)
        
        # 3. 安装与系统设置标签页
        setup_frame = ttk.Frame(notebook)
        notebook.add(setup_frame, text="安装与系统设置")
        
        # 安装与系统设置标签页内容
        setup_canvas = tk.Canvas(setup_frame)
        setup_scrollbar = ttk.Scrollbar(setup_frame, orient="vertical", command=setup_canvas.yview)
        setup_inner_frame = ttk.Frame(setup_canvas)
        
        setup_inner_frame.bind(
            "<Configure>",
            lambda e: setup_canvas.configure(scrollregion=setup_canvas.bbox("all"))
        )
        
        setup_canvas.create_window((0, 0), window=setup_inner_frame, anchor="nw")
        setup_canvas.configure(yscrollcommand=setup_scrollbar.set)
        
        setup_canvas.pack(side="left", fill="both", expand=True)
        setup_scrollbar.pack(side="right", fill="y")
        
        # 安装路径设置
        path_frame = ttk.LabelFrame(setup_inner_frame, text="安装路径设置", padding="10")
        path_frame.pack(fill=tk.X, pady=10)
        
        # 安装路径
        install_path_frame = ttk.Frame(path_frame)
        install_path_frame.pack(fill=tk.X, pady=5)
        
        path_label = ttk.Label(install_path_frame, text="安装路径:", width=10)
        path_label.pack(side=tk.LEFT, padx=5)
        
        path_entry = ttk.Entry(install_path_frame, textvariable=self.install_path, width=50)
        path_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(install_path_frame, text="浏览", command=self.browse_install_path, width=8)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        # 安装选项
        install_options_frame = ttk.LabelFrame(setup_inner_frame, text="安装选项", padding="10")
        install_options_frame.pack(fill=tk.X, pady=10)
        
        # 静默安装选项
        silent_check = ttk.Checkbutton(install_options_frame, text="静默安装", variable=self.silent_install)
        silent_check.pack(anchor=tk.W, pady=5)
        
        # 系统设置
        sys_settings_frame = ttk.LabelFrame(setup_inner_frame, text="系统设置", padding="10")
        sys_settings_frame.pack(fill=tk.X, pady=10)
        
        # 禁用系统自动更新选项
        update_check = ttk.Checkbutton(sys_settings_frame, text="禁用系统自动更新", variable=self.disable_auto_update)
        update_check.pack(anchor=tk.W, pady=5)
        
        # 设置屏幕常亮选项
        screen_check = ttk.Checkbutton(sys_settings_frame, text="设置屏幕常亮", variable=self.keep_screen_on)
        screen_check.pack(anchor=tk.W, pady=5)
        
        # 确认按钮区域（放置在主窗口底部）
        confirm_frame = ttk.Frame(settings_window)
        confirm_frame.pack(fill=tk.X, padx=5, pady=5)
        
        confirm_btn = ttk.Button(confirm_frame, text="确认", command=lambda: self.save_settings(settings_window), width=15)
        confirm_btn.pack(side=tk.RIGHT, padx=5)
        
        cancel_btn = ttk.Button(confirm_frame, text="取消", command=settings_window.destroy, width=15)
        cancel_btn.pack(side=tk.RIGHT, padx=5)
    
    def update_tree_item(self, software_id):
        """更新Treeview中的项目显示"""
        if software_id in self.software_vars:
            selected = self.software_vars[software_id]["selected"].get()
            startup = self.software_vars[software_id]["startup"].get()
            
            # 更新Treeview显示
            self.software_tree.item(
                str(software_id),
                values=(
                    "✓" if selected else "",
                    self.software_data[software_id].get("name", "未知软件"),
                    "✓" if startup else ""
                )
            )
    
    def load_software_list(self):
        """加载软件列表"""
        # 清空Treeview
        for item in self.software_tree.get_children():
            self.software_tree.delete(item)
        
        # 清空变量字典
        self.software_vars.clear()
        
        # 读取配置文件
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 获取软件列表
            self.software_data = config.get('local_software', [])
            
            # 添加到Treeview
            for i, software in enumerate(self.software_data):
                # 创建变量
                selected_var = tk.BooleanVar(value=True)  # 默认选中
                startup_var = tk.BooleanVar(value=not software.get("disable_startup", True))  # 开机自启动状态
                
                # 存储变量
                self.software_vars[i] = {
                    "selected": selected_var,
                    "startup": startup_var
                }
                
                # 添加到Treeview
                self.software_tree.insert(
                    "",
                    tk.END,
                    iid=str(i),
                    values=(
                        "✓" if selected_var.get() else "",
                        software.get("name", "未知软件"),
                        "✓" if startup_var.get() else ""
                    )
                )
            
        except Exception as e:
            messagebox.showerror("错误", f"无法加载软件列表: {str(e)}")
    
    def select_all_software(self):
        """全选软件"""
        for i in range(len(self.software_data)):
            if i in self.software_vars:
                self.software_vars[i]["selected"].set(True)
                self.update_tree_item(i)
    
    def deselect_all_software(self):
        """取消全选软件"""
        for i in range(len(self.software_data)):
            if i in self.software_vars:
                self.software_vars[i]["selected"].set(False)
                self.update_tree_item(i)
    
    
    
    def browse_install_path(self):
        """浏览安装路径"""
        path = filedialog.askdirectory(initialdir=self.install_path.get(), title="选择安装路径")
        if path:
            self.install_path.set(path)
    
    def save_settings(self, settings_window):
        """保存设置"""
        # 获取选中的软件和开机自启动设置
        self.selected_software = []
        for software_id in range(len(self.software_data)):
            if software_id in self.software_vars:
                selected = self.software_vars[software_id]["selected"].get()
                if selected:
                    # 更新软件的开机自启动设置
                    startup = self.software_vars[software_id]["startup"].get()
                    self.software_data[software_id]["disable_startup"] = not startup
                    # 添加到选中列表
                    self.selected_software.append(self.software_data[software_id])
        
        if not self.selected_software:
            messagebox.showwarning("警告", "请至少选择一个要安装的软件")
            return
        
        # 保存设置到配置文件（如果需要持久化）
        # 这里可以添加保存配置文件的代码，目前只保存在内存中
        
        settings_window.destroy()
        messagebox.showinfo("提示", "设置已保存")
    
    def import_install_packages(self):
        """导入安装包，支持自动识别软件名"""
        # 打开文件选择对话框，允许选择多个exe文件
        file_paths = filedialog.askopenfilenames(
            title="选择安装包文件",
            filetypes=[("可执行文件", "*.exe"), ("所有文件", "*.*")],
            multiple=True
        )
        
        if not file_paths:
            return
        
        # 自动识别软件名并添加到软件列表
        for file_path in file_paths:
            # 从文件名中提取软件名
            file_name = os.path.basename(file_path)
            
            # 自动识别软件名（移除版本号和后缀）
            software_name = self.auto_detect_software_name(file_name)
            
            # 创建软件配置
            software = {
                "name": software_name,
                "path": file_path,
                "install_args": "/S",  # 默认静默安装参数
                "silent_install": True,  # 默认静默安装
                "disable_startup": True,  # 默认禁用开机自启动
                "type": "normal"  # 普通软件类型
            }
            
            # 添加到软件数据
            software_id = len(self.software_data)
            self.software_data.append(software)
            
            # 创建变量
            selected_var = tk.BooleanVar(value=True)  # 默认选中
            startup_var = tk.BooleanVar(value=False)  # 默认禁用开机自启动
            
            # 存储变量
            self.software_vars[software_id] = {
                "selected": selected_var,
                "startup": startup_var
            }
            
            # 添加到Treeview
            self.software_tree.insert(
                "",
                tk.END,
                iid=str(software_id),
                values=(
                    "✓" if selected_var.get() else "",
                    software_name,
                    "✓" if startup_var.get() else ""
                )
            )
        
        messagebox.showinfo("提示", f"成功导入 {len(file_paths)} 个安装包")
    
    def auto_detect_software_name(self, file_name):
        """从文件名自动识别软件名"""
        # 移除文件后缀
        name = os.path.splitext(file_name)[0]
        
        # 常见的版本号模式，用于分割软件名和版本号
        import re
        
        # 模式1: 数字.数字.数字 格式的版本号
        version_pattern = r"(\d+\.\d+(\.\d+)*)"
        # 模式2: _数字_ 或 -数字- 格式的版本号
        underscore_version_pattern = r"[_-]\d+[_-]"
        # 模式3: 空格数字空格 格式的版本号
        space_version_pattern = r"\s\d+\s"
        
        # 尝试分割版本号
        for pattern in [version_pattern, underscore_version_pattern, space_version_pattern]:
            match = re.search(pattern, name)
            if match:
                # 截取版本号之前的部分作为软件名
                name = name[:match.start()].strip()
                break
        
        # 清理常见的安装包前缀/后缀
        clean_patterns = [
            r"^Setup", r"^setup", r"^Installer", r"^installer",
            r"_Setup$", r"_setup$", r"_Installer$", r"_installer$",
            r"-Setup$", r"-setup$", r"-Installer$", r"-installer$",
            r"\d+$"  # 移除末尾的数字
        ]
        
        for pattern in clean_patterns:
            name = re.sub(pattern, "", name).strip()
        
        # 替换下划线和连字符为空格
        name = name.replace("_", " ").replace("-", " ")
        
        # 移除多余的空格
        name = re.sub(r"\s+", " ", name).strip()
        
        # 如果识别失败，返回原始文件名
        if not name:
            name = os.path.splitext(file_name)[0]
        
        return name
    
    def browse_package_path(self):
        """浏览安装包路径"""
        # 打开文件夹选择对话框
        folder_path = filedialog.askdirectory(title="选择安装包所在文件夹")
        if folder_path:
            self.package_path_var.set(folder_path)
    
    def refresh_package_list(self):
        """刷新安装包列表，检测路径下的.exe文件"""
        # 获取安装包路径
        package_path = self.package_path_var.get()
        
        if not package_path:
            messagebox.showwarning("警告", "请先选择安装包路径")
            return
        
        # 检查路径是否存在
        if not os.path.exists(package_path):
            messagebox.showerror("错误", "所选路径不存在")
            return
        
        # 清空现有软件列表（保留Office配置）
        office_software = []
        for software in self.software_data:
            if software.get("type") == "office":
                office_software.append(software)
        
        self.software_data = office_software
        
        # 清空Treeview
        for item in self.software_tree.get_children():
            self.software_tree.delete(item)
        
        # 清空变量字典
        self.software_vars.clear()
        
        # 遍历路径下的所有.exe文件
        exe_files = []
        for file_name in os.listdir(package_path):
            if file_name.lower().endswith(".exe"):
                exe_files.append(file_name)
        
        if not exe_files:
            messagebox.showinfo("提示", "所选路径下未找到可执行文件")
            # 直接更新Treeview，显示仅有的Office配置
            for i, software in enumerate(self.software_data):
                # 创建变量
                selected_var = tk.BooleanVar(value=True)  # 默认选中
                startup_var = tk.BooleanVar(value=not software.get("disable_startup", True))  # 开机自启动状态
                
                # 存储变量
                self.software_vars[i] = {
                    "selected": selected_var,
                    "startup": startup_var
                }
                
                # 添加到Treeview
                self.software_tree.insert(
                    "",
                    tk.END,
                    iid=str(i),
                    values=(
                        "✓" if selected_var.get() else "",
                        software.get("name", "未知软件"),
                        "✓" if startup_var.get() else ""
                    )
                )
            return
        
        # 为每个.exe文件创建软件配置
        for file_name in exe_files:
            # 自动识别软件名
            software_name = self.auto_detect_software_name(file_name)
            
            # 创建软件配置
            software = {
                "name": software_name,
                "path": os.path.join(package_path, file_name),
                "install_args": "/S",  # 默认静默安装参数
                "silent_install": True,  # 默认静默安装
                "disable_startup": True,  # 默认禁用开机自启动
                "type": "normal"  # 普通软件类型
            }
            
            # 添加到软件数据
            self.software_data.append(software)
        
        # 直接更新Treeview，显示包括新检测到的EXE文件在内的所有软件
        for i, software in enumerate(self.software_data):
            # 创建变量
            selected_var = tk.BooleanVar(value=True)  # 默认选中
            startup_var = tk.BooleanVar(value=not software.get("disable_startup", True))  # 开机自启动状态
            
            # 存储变量
            self.software_vars[i] = {
                "selected": selected_var,
                "startup": startup_var
            }
            
            # 添加到Treeview
            self.software_tree.insert(
                "",
                tk.END,
                iid=str(i),
                values=(
                    "✓" if selected_var.get() else "",
                    software.get("name", "未知软件"),
                    "✓" if startup_var.get() else ""
                )
            )
        
        # 计算实际的Office配置数量
        actual_office_count = 0
        for software in self.software_data:
            if software.get("type") == "office":
                actual_office_count += 1
        
        # 报告包括Office在内的总软件数量
        total_software = len(self.software_data)
        self.add_log(f"成功检测到 {total_software} 个安装包，其中包括 {len(exe_files)} 个扫描文件和 {actual_office_count} 个Office配置")
        messagebox.showinfo("提示", f"成功检测到 {total_software} 个安装包")
    
    def browse_office_path(self):
        """浏览Office安装路径"""
        # 打开文件夹选择对话框
        folder_path = filedialog.askdirectory(title="选择Office安装包文件夹")
        if folder_path:
            self.office_path_var.set(folder_path)
    
    def confirm_office_path(self):
        """确认Office路径，并检测setup.exe是否存在"""
        # 获取Office路径
        office_path = self.office_path_var.get()
        
        if not office_path:
            messagebox.showwarning("警告", "请先选择Office安装路径")
            return
        
        # 检测setup.exe是否存在
        setup_path = os.path.join(office_path, "setup.exe")
        if not os.path.exists(setup_path):
            messagebox.showerror("错误", "所选文件夹中未找到setup.exe文件，请重新选择")
            return
        
        # 检查是否已存在Office配置
        office_exists = False
        for software in self.software_data:
            if software.get("type") == "office":
                office_exists = True
                # 更新现有Office配置
                software["path"] = setup_path
                # 更新Treeview中的显示
                for i, data in enumerate(self.software_data):
                    if data.get("type") == "office":
                        self.update_tree_item(i)
                break
        
        if not office_exists:
            # 创建Office软件配置
            office_software = {
                "name": "Office",
                "path": setup_path,
                "install_args": "/quiet /norestart",
                "silent_install": True,
                "disable_startup": True,
                "type": "office"
            }
            
            # 添加到软件数据
            software_id = len(self.software_data)
            self.software_data.append(office_software)
            
            # 创建变量
            selected_var = tk.BooleanVar(value=True)  # 默认选中
            startup_var = tk.BooleanVar(value=False)  # 默认禁用开机自启动
            
            # 存储变量
            self.software_vars[software_id] = {
                "selected": selected_var,
                "startup": startup_var
            }
            
            # 添加到Treeview
            self.software_tree.insert(
                "",
                tk.END,
                iid=str(software_id),
                values=(
                    "✓" if selected_var.get() else "",
                    "Office",
                    "✓" if startup_var.get() else ""
                )
            )
        
        messagebox.showinfo("提示", "Office安装路径已设置完成")
    
    def open_log_folder(self):
        """打开详细日志文件"""
        
        try:
            # 直接打开详细日志文件
            subprocess.Popen(f'explorer "{self.detailed_log_file}"')
            self.add_log(f"已打开详细日志文件: {self.detailed_log_file}")
        except Exception as e:
            self.add_log(f"打开详细日志文件失败: {str(e)}")
            messagebox.showerror("错误", f"打开详细日志文件失败: {str(e)}")
    
    def initialize_check(self):
        """初始化检查"""
        # 检查配置文件是否存在
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                software_list = config.get('local_software', [])
                self.add_log(f"配置文件检查通过，发现 {len(software_list)} 个软件")
            except Exception as e:
                self.add_log(f"错误: 配置文件读取失败 - {str(e)}")
        else:
            self.add_log(f"错误: 配置文件不存在 - {self.config_path}")
    
    def refresh_config(self):
        """重新加载配置文件"""
        self.add_log("开始刷新配置文件...")
        # 检查配置文件是否存在
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # 更新软件数据（保留当前扫描的软件，只更新配置文件中的office配置）
                current_software = self.software_data.copy()
                office_software = []
                config_office = []
                
                # 从配置文件读取office配置
                for software in config.get('local_software', []):
                    if software.get('type') == 'office':
                        config_office.append(software)
                
                # 合并office配置
                for software in current_software:
                    if software.get('type') != 'office':
                        office_software.append(software)
                
                # 添加配置文件中的office配置
                office_software.extend(config_office)
                
                self.software_data = office_software
                software_count = len(self.software_data)
                self.add_log(f"配置文件刷新成功，发现 {software_count} 个软件")
                # 如果设置窗口打开，这里不需要额外处理，因为设置窗口是模态的，打开时无法点击主界面按钮
            except Exception as e:
                self.add_log(f"错误: 配置文件刷新失败 - {str(e)}")
        else:
            self.add_log(f"错误: 配置文件不存在 - {self.config_path}")
    
    def add_log(self, message, is_detailed=False):
        """添加日志
        is_detailed: True表示详细日志，仅写入文件；False表示简略日志，同时写入界面和文件
        """
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        # 线程安全的日志添加
        with self.log_lock:
            # 所有日志都写入详细日志
            self.detailed_log_content.append(log_entry)
            
            # 简略日志才显示在界面上
            if not is_detailed:
                self.log_content.append(log_entry)
                self.log_text.insert(tk.END, log_entry)
                self.log_text.see(tk.END)  # 滚动到最新日志
            
            # 写入详细日志文件
            try:
                with open(self.detailed_log_file, 'a', encoding='utf-8') as f:
                    f.write(log_entry)
            except Exception as e:
                # 写入日志文件失败时，仅在界面显示错误
                if not is_detailed:
                    error_entry = f"[{timestamp}] 写入日志文件失败: {str(e)}\n"
                    self.log_content.append(error_entry)
                    self.log_text.insert(tk.END, error_entry)
                    self.log_text.see(tk.END)
    
    def install_software(self, software, index):
        """在单个线程中安装软件"""
        name = software.get('name', '未知软件')
        path = software.get('path', '')
        install_args = software.get('install_args', '')
        silent_install = self.silent_install.get()
        disable_startup = self.disable_startup.get()
        software_type = software.get('type', 'normal')
        
        # 特殊处理火绒安全软件（sysdiag）
        if "火绒安全" in name or "sysdiag" in name.lower():
            disable_startup = False  # 火绒安全始终允许开机自启动，不受安装设置控制
        
        # 根据软件类型处理路径
        if software_type == "office":
            # Office软件：直接使用完整路径
            package_path = path
            # 验证Office Setup.exe是否存在
            if not os.path.exists(package_path):
                self.add_log(f"错误: Office安装文件不存在 - {package_path}")
                return
            
            # 使用Office的静默安装参数
            cmd = f'"{package_path}" {install_args}'
        else:
            # 普通软件：直接使用完整路径
            package_path = path
            
            # 验证安装文件是否存在
            if not os.path.exists(package_path):
                self.add_log(f"错误: 安装文件不存在 - {package_path}")
                return
            
            # 构建命令
            cmd = f'"{package_path}" {install_args}'
            
            # 添加静默安装参数（如果需要）
            if silent_install and "sysdiag" not in name.lower():
                cmd = f'"{package_path}" /S'
        
        # 添加开始安装日志（简略日志）
        self.add_log(f"[{index}/{self.total_software}] 开始安装: {name}")
        # 详细日志只写入文件
        self.add_log(f"安装路径: {package_path}", is_detailed=True)
        self.add_log(f"安装参数: {install_args}", is_detailed=True)
        self.add_log(f"静默安装: {'是' if silent_install else '否'}", is_detailed=True)
        self.add_log(f"禁用开机启动: {'是' if disable_startup else '否'}", is_detailed=True)
        self.add_log(f"软件类型: {software_type}", is_detailed=True)
        
        try:
            # 执行安装
            start_time = time.time()
            result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
            end_time = time.time()
            
            # 记录安装结果（简略日志）
            self.add_log(f"[{index}/{self.total_software}] 安装成功: {name}")
            # 详细日志只写入文件
            self.add_log(f"安装耗时: {round(end_time - start_time, 2)} 秒", is_detailed=True)
            self.add_log(f"返回代码: {result.returncode}", is_detailed=True)
            
            if result.stdout and result.stdout.strip():
                self.add_log(f"标准输出: {result.stdout.strip()[:200]}...", is_detailed=True)
            
            if result.stderr and result.stderr.strip():
                self.add_log(f"标准错误: {result.stderr.strip()[:200]}...", is_detailed=True)
                
        except subprocess.CalledProcessError as e:
            # 记录安装结果（简略日志）
            self.add_log(f"[{index}/{self.total_software}] 安装失败: {name}")
            # 详细日志只写入文件
            self.add_log(f"错误信息: {str(e)}", is_detailed=True)
            self.add_log(f"返回代码: {e.returncode}", is_detailed=True)
            
            if e.stdout and e.stdout.strip():
                self.add_log(f"标准输出: {e.stdout.strip()[:200]}...", is_detailed=True)
            
            if e.stderr and e.stderr.strip():
                self.add_log(f"标准错误: {e.stderr.strip()[:200]}...", is_detailed=True)
        except Exception as e:
            # 记录安装结果（简略日志）
            self.add_log(f"[{index}/{self.total_software}] 安装异常: {name}")
            # 详细日志只写入文件
            self.add_log(f"错误类型: {type(e).__name__}", is_detailed=True)
            self.add_log(f"错误信息: {str(e)}", is_detailed=True)
        finally:
            self.add_log("", is_detailed=True)
            
            # 更新已安装计数和进度
            with self.log_lock:
                self.installed_count.set(self.installed_count.get() + 1)
                progress = (self.installed_count.get() / self.total_software) * 100
                self.progress_var.set(progress)
                self.status_label.config(text=f"已安装: {self.installed_count.get()} / {self.total_software}")
    
    def disable_windows_auto_update(self):
        """禁用Windows系统自动更新"""
        self.add_log("正在禁用Windows系统自动更新...")
        
        try:
            # 使用管理员权限运行命令来禁用自动更新
            cmds = [
                # 禁用Windows Update服务
                "sc config wuauserv start= disabled",
                "sc stop wuauserv",
                # 禁用Background Intelligent Transfer Service
                "sc config bits start= disabled",
                "sc stop bits",
                # 禁用Update Orchestrator Service
                "sc config UsoSvc start= disabled",
                "sc stop UsoSvc",
                # 禁用Delivery Optimization服务
                "sc config DoSvc start= disabled",
                "sc stop DoSvc",
            ]
            
            for cmd in cmds:
                result = subprocess.run(
                    f"powershell -Command Start-Process cmd -ArgumentList '/c {cmd}' -Verb RunAs -Wait -WindowStyle Hidden",
                    shell=True,
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    self.add_log(f"成功执行: {cmd}")
                else:
                    self.add_log(f"执行失败: {cmd}")
                    self.add_log(f"错误信息: {result.stderr.strip()}")
            
            self.add_log("Windows系统自动更新已禁用")
        except Exception as e:
            self.add_log(f"禁用Windows自动更新失败: {str(e)}")
    
    def set_screen_always_on(self):
        """设置屏幕常亮"""
        self.add_log("正在设置屏幕常亮...")
        
        try:
            # 获取当前活动的电源计划
            get_plan_cmd = "powercfg /getactivescheme"
            result = subprocess.run(get_plan_cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                # 提取电源计划GUID
                plan_guid = result.stdout.split()[3]
                self.add_log(f"当前电源计划: {plan_guid}")
                
                # 设置屏幕常亮（关闭显示器超时设置为0）
                cmds = [
                    # 交流电源下关闭显示器超时设为0（从不）
                    f"powercfg /setacvalueindex {plan_guid} 7516b95f-f776-4464-8c53-06167f40cc99 3c0bc021-c8a8-4e07-a973-6b14cbcb2b7e 0",
                    # 直流电源下关闭显示器超时设为0（从不）
                    f"powercfg /setdcvalueindex {plan_guid} 7516b95f-f776-4464-8c53-06167f40cc99 3c0bc021-c8a8-4e07-a973-6b14cbcb2b7e 0",
                    # 交流电源下系统睡眠超时设为0（从不）
                    f"powercfg /setacvalueindex {plan_guid} 238c9fa8-0aad-41ed-83f4-97be242c8f20 29f6c1db-86da-48c5-9fdb-f2b67b1f44da 0",
                    # 直流电源下系统睡眠超时设为0（从不）
                    f"powercfg /setdcvalueindex {plan_guid} 238c9fa8-0aad-41ed-83f4-97be242c8f20 29f6c1db-86da-48c5-9fdb-f2b67b1f44da 0",
                    # 更新电源计划
                    f"powercfg /setactive {plan_guid}",
                ]
                
                for cmd in cmds:
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                    if result.returncode == 0:
                        self.add_log(f"成功执行: {cmd}")
                    else:
                        self.add_log(f"执行失败: {cmd}")
                        self.add_log(f"错误信息: {result.stderr.strip()}")
                
                self.add_log("屏幕常亮设置已完成")
            else:
                self.add_log("获取电源计划失败")
                self.add_log(f"错误信息: {result.stderr.strip()}")
        except Exception as e:
            self.add_log(f"设置屏幕常亮失败: {str(e)}")
    
    def start_installation(self):
        """开始安装过程"""
        if self.is_installing:
            self.add_log("安装正在进行中，请不要重复点击")
            messagebox.showinfo("提示", "安装正在进行中，请不要重复点击")
            return
        
        # 检查是否选择了软件
        if not self.selected_software:
            self.add_log("请先点击'设置'按钮选择要安装的软件")
            messagebox.showinfo("提示", "请先点击'设置'按钮选择要安装的软件")
            return
        
        # 获取线程数
        thread_count = self.thread_count.get()
        if thread_count < 1 or thread_count > 10:
            self.add_log("错误: 线程数必须在1-10之间")
            messagebox.showerror("错误", "线程数必须在1-10之间")
            return
        
        self.is_installing = True
        self.add_log(f"开始安装，使用 {thread_count} 线程")
        
        try:
            self.total_software = len(self.selected_software)
            self.installed_count.set(0)
            self.progress_var.set(0)
            self.status_label.config(text=f"已安装: 0 / {self.total_software}")
            
            self.add_log(f"共需安装 {self.total_software} 个软件")
            self.add_log(f"静默安装: {'是' if self.silent_install.get() else '否'}")
            self.add_log(f"禁用开机启动: {'是' if self.disable_startup.get() else '否'}")
            self.add_log(f"禁用系统自动更新: {'是' if self.disable_auto_update.get() else '否'}")
            self.add_log(f"设置屏幕常亮: {'是' if self.keep_screen_on.get() else '否'}")
            
            # 桌面路径和日志文件路径
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            self.log_file = os.path.join(desktop_path, f"xtc_setup_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
            
            # 执行系统设置
            if self.disable_auto_update.get():
                self.disable_windows_auto_update()
            
            if self.keep_screen_on.get():
                self.set_screen_always_on()
            
            # 使用线程池并发安装软件
            max_workers = min(thread_count, self.total_software)  # 最大并发数为用户指定值或软件总数
            
            def install_thread():
                """安装线程"""
                try:
                    with ThreadPoolExecutor(max_workers=max_workers) as executor:
                        # 提交所有安装任务
                        futures = []
                        for i, software in enumerate(self.selected_software, 1):
                            futures.append(executor.submit(self.install_software, software, i))
                        
                        # 等待所有任务完成
                        for future in futures:
                            future.result()
                except Exception as e:
                    self.add_log(f"线程池执行异常: {str(e)}")
                finally:
                    # 安装完成
                    self.add_log("===== 安装完成 ====")
                    self.add_log(f"结束时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    # 写入日志文件
                    try:
                        # 确保日志文件夹存在
                        os.makedirs(desktop_path, exist_ok=True)
                        with open(self.log_file, 'w', encoding='utf-8') as f:
                            f.writelines(self.log_content)
                        self.add_log(f"日志已保存到桌面: {os.path.basename(self.log_file)}")
                    except Exception as e:
                        self.add_log(f"写入日志失败: {str(e)}")
                    
                    self.is_installing = False
                    # 显示安装完成提示
                    self.root.after(0, lambda: messagebox.showinfo("提示", "所有软件安装完成！日志已保存到桌面。"))
            
            # 启动安装线程
            threading.Thread(target=install_thread, daemon=True).start()
            
        except Exception as e:
            self.add_log(f"程序执行异常: {str(e)}")
            self.is_installing = False
            messagebox.showerror("错误", f"程序执行异常: {str(e)}")

def is_admin():
    """检查是否具有管理员权限"""
    import ctypes
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    """以管理员权限重新运行程序"""
    import sys
    import ctypes
    
    # 获取当前脚本路径
    script = os.path.abspath(sys.argv[0])
    
    # 以管理员权限重新运行
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        sys.executable,
        f'"{script}"',
        None,
        1  # SW_SHOWNORMAL
    )


def main():
    """主函数"""
    # 创建主窗口
    root = tk.Tk()
    
    # 设置中文支持
    root.option_add("*Font", "SimHei 10")
    
    # 创建应用实例
    app = XTCSetupGUI(root)
    
    # 运行主循环
    root.mainloop()

if __name__ == "__main__":
    # 检查是否具有管理员权限，没有则重新以管理员权限运行
    if not is_admin():
        run_as_admin()
    else:
        main()