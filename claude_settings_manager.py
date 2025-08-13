import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
from datetime import datetime
import shutil
from threading import Timer

class ClaudeSettingsManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Claude Settings 配置管理器")
        self.root.geometry("600x500")
        
        # 配置文件存储路径
        self.config_dir = "claude_configs"
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
        
        # 当前选中的配置
        self.current_config = None
        
        self.create_widgets()
        self.load_config_list()
    
    def create_widgets(self):
        # 配置选择区域
        select_frame = ttk.LabelFrame(self.root, text="选择配置", padding=10)
        select_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(select_frame, text="已保存的配置:").pack(side='left', padx=5)
        
        self.config_combo = ttk.Combobox(select_frame, state='readonly', width=30)
        self.config_combo.pack(side='left', padx=5, fill='x', expand=True)
        self.config_combo.bind('<<ComboboxSelected>>', self.on_config_selected)
        
        ttk.Button(select_frame, text="加载", command=self.load_selected_config).pack(side='left', padx=5)
        ttk.Button(select_frame, text="删除", command=self.delete_config).pack(side='left', padx=5)
        
        # 配置编辑区域
        edit_frame = ttk.LabelFrame(self.root, text="配置编辑", padding=10)
        edit_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # ANTHROPIC_AUTH_TOKEN
        ttk.Label(edit_frame, text="ANTHROPIC_AUTH_TOKEN:").grid(row=0, column=0, sticky='w', pady=5)
        self.token_entry = ttk.Entry(edit_frame, show="*", width=50)
        self.token_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # ANTHROPIC_BASE_URL
        ttk.Label(edit_frame, text="ANTHROPIC_BASE_URL:").grid(row=1, column=0, sticky='w', pady=5)
        self.url_entry = ttk.Entry(edit_frame, width=50)
        self.url_entry.grid(row=1, column=1, padx=5, pady=5)
        
        # 模型选择
        ttk.Label(edit_frame, text="Model:").grid(row=2, column=0, sticky='w', pady=5)
        self.model_var = tk.StringVar(value="opus")
        model_combo = ttk.Combobox(edit_frame, textvariable=self.model_var, 
                                  values=["opus", "sonnet", "haiku"], state='readonly', width=10)
        model_combo.grid(row=2, column=1, padx=5, pady=5, sticky='w')
        
        # Max Tokens
        ttk.Label(edit_frame, text="Max Output Tokens:").grid(row=3, column=0, sticky='w', pady=5)
        self.tokens_var = tk.StringVar(value="32000")
        tokens_entry = ttk.Entry(edit_frame, textvariable=self.tokens_var, width=10)
        tokens_entry.grid(row=3, column=1, padx=5, pady=5, sticky='w')
        
        # 禁用非必要流量
        self.disable_traffic_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(edit_frame, text="禁用非必要流量", 
                       variable=self.disable_traffic_var).grid(row=4, column=0, columnspan=2, pady=5)
        
        # 按钮区域
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(button_frame, text="保存配置", command=self.save_config).pack(side='left', padx=5)
        ttk.Button(button_frame, text="应用配置", command=self.apply_config).pack(side='left', padx=5)
        ttk.Button(button_frame, text="备份当前配置", command=self.backup_current).pack(side='left', padx=5)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief='sunken', anchor='w')
        status_bar.pack(fill='x', side='bottom', padx=10, pady=5)
        
        # 创建弹幕提示窗口
        self.popup_window = None
        self.popup_label = None
    
    def load_config_list(self):
        """加载配置文件列表"""
        self.config_combo['values'] = []
        configs = []
        for file in os.listdir(self.config_dir):
            if file.endswith('.json'):
                configs.append(file[:-5])  # 去掉.json后缀
        self.config_combo['values'] = sorted(configs)
    
    def on_config_selected(self, event):
        """配置选中事件"""
        self.load_selected_config()
    
    def load_selected_config(self):
        """加载选中的配置"""
        config_name = self.config_combo.get()
        if not config_name:
            return
        
        config_path = os.path.join(self.config_dir, f"{config_name}.json")
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 填充界面
            env_config = config.get('env', {})
            self.token_entry.delete(0, tk.END)
            self.token_entry.insert(0, env_config.get('ANTHROPIC_AUTH_TOKEN', ''))
            
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, env_config.get('ANTHROPIC_BASE_URL', ''))
            
            self.model_var.set(config.get('model', 'opus'))
            self.tokens_var.set(config.get('env', {}).get('CLAUDE_CODE_MAX_OUTPUT_TOKENS', '32000'))
            self.disable_traffic_var.set(config.get('env', {}).get('CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC', 1) == 1)
            
            self.status_var.set(f"已加载配置: {config_name}")
            
        except Exception as e:
            self.show_popup(f"加载配置失败: {str(e)}", error=True)
    
    def save_config(self):
        """保存当前配置"""
        config_name = tk.simpledialog.askstring("保存配置", "请输入配置名称:")
        if not config_name:
            return
        
        config = {
            "env": {
                "ANTHROPIC_AUTH_TOKEN": self.token_entry.get(),
                "ANTHROPIC_BASE_URL": self.url_entry.get(),
                "CLAUDE_CODE_MAX_OUTPUT_TOKENS": self.tokens_var.get(),
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": 1 if self.disable_traffic_var.get() else 0
            },
            "permissions": {
                "allow": [],
                "deny": []
            }
        }
        
        config_path = os.path.join(self.config_dir, f"{config_name}.json")
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.load_config_list()
            self.config_combo.set(config_name)
            self.status_var.set(f"配置已保存: {config_name}")
            self.show_popup("配置保存成功！")
            
        except Exception as e:
            self.show_popup(f"保存配置失败: {str(e)}", error=True)
    
    def delete_config(self):
        """删除配置"""
        config_name = self.config_combo.get()
        if not config_name:
            return
        
        if tk.messagebox.askyesno("确认", f"确定要删除配置 '{config_name}' 吗？"):
            config_path = os.path.join(self.config_dir, f"{config_name}.json")
            try:
                os.remove(config_path)
                self.load_config_list()
                self.status_var.set(f"已删除配置: {config_name}")
                self.show_popup("配置删除成功！")
            except Exception as e:
                self.show_popup(f"删除配置失败: {str(e)}", error=True)
    
    def apply_config(self):
        """应用配置到Claude设置"""
        config = {
            "env": {
                "ANTHROPIC_AUTH_TOKEN": self.token_entry.get(),
                "ANTHROPIC_BASE_URL": self.url_entry.get(),
                "CLAUDE_CODE_MAX_OUTPUT_TOKENS": self.tokens_var.get(),
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": 1 if self.disable_traffic_var.get() else 0
            },
            "permissions": {
                "allow": [],
                "deny": []
            }
        }
        
        # Claude设置文件路径
        settings_path = os.path.expanduser("~\\.claude\\settings.json")
        
        # 创建备份
        if os.path.exists(settings_path):
            backup_path = f"{settings_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(settings_path, backup_path)
            self.status_var.set(f"已创建备份: {os.path.basename(backup_path)}")
        
        try:
            with open(settings_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.status_var.set("配置已应用到Claude设置")
            self.show_popup("配置已成功应用到Claude！请重启Claude以使配置生效。")
            
        except Exception as e:
            self.show_popup(f"应用配置失败: {str(e)}", error=True)
    
    def backup_current(self):
        """备份当前Claude配置"""
        settings_path = os.path.expanduser("~\\.claude\\settings.json")
        if not os.path.exists(settings_path):
            self.show_popup("没有找到Claude配置文件", warning=True)
            return
        
        # 读取当前配置
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 生成备份名称
            backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            backup_path = os.path.join(self.config_dir, f"{backup_name}.json")
            
            # 保存备份
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.load_config_list()
            self.config_combo.set(backup_name)
            self.status_var.set(f"已备份当前配置: {backup_name}")
            self.show_popup("当前配置已备份！")
            
        except Exception as e:
            self.show_popup(f"备份配置失败: {str(e)}", error=True)
    
    def show_popup(self, message, error=False, warning=False):
        """显示弹幕式提示"""
        if self.popup_window:
            self.popup_window.destroy()
        
        # 创建弹幕窗口
        self.popup_window = tk.Toplevel(self.root)
        self.popup_window.overrideredirect(True)  # 无边框窗口
        
        # 设置窗口属性
        self.popup_window.attributes('-topmost', True)  # 置顶
        self.popup_window.attributes('-alpha', 0.9)  # 半透明
        
        # 计算窗口大小和位置
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = 400
        window_height = 60
        x = (screen_width - window_width) // 2
        y = screen_height // 3  # 在屏幕1/3处显示
        
        self.popup_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # 设置背景色
        if error:
            bg_color = "#ff4444"  # 红色
        elif warning:
            bg_color = "#ffaa00"  # 橙色
        else:
            bg_color = "#44ff44"  # 绿色
        
        # 创建标签
        self.popup_label = tk.Label(
            self.popup_window,
            text=message,
            bg=bg_color,
            fg="white",
            font=("微软雅黑", 12),
            pady=15
        )
        self.popup_label.pack(expand=True, fill='both')
        
        # 添加圆角效果
        self.popup_window.configure(bg=bg_color)
        
        # 2秒后自动关闭
        timer = Timer(2.0, self.close_popup)
        timer.start()
    
    def close_popup(self):
        """关闭弹幕窗口"""
        if self.popup_window:
            self.popup_window.destroy()
            self.popup_window = None

if __name__ == "__main__":
    root = tk.Tk()
    app = ClaudeSettingsManager(root)
    root.mainloop()