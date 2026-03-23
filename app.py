import os
import customtkinter as ctk
from tkinter import messagebox, filedialog
import winreg
import shutil as sht
import subprocess
from hPyT import opacity
from PIL import Image
import time
import threading
import pystray  
import sys
import tkinter as tk

user = os.getlogin()
basePath = f"C:/Users/{user}/DesktopProfiles"
profileFile = f"{basePath}/active_profile.txt"
tempMarkerFile = f"{basePath}/.temp_active"
defaultDesktop = f"C:/Users/{user}/Desktop"

resourcesPath = f"{basePath}/resources"
os.makedirs(resourcesPath, exist_ok=True)

# colors
PRIMARY_COLOR = "#1f538d"
ACCENT_COLOR = "#3a7ebf"
DANGER_COLOR = "#e63946"
SUCCESS_COLOR = "#2a9d8f"
TEMP_COLOR = "#f4a261"

def apply_theme(theme_path):
    if not os.path.exists(theme_path):
        print(f"Theme '{theme_path}' doesn't exist.")
        return False
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, "CurrentTheme", 0, winreg.REG_SZ, theme_path)
            
        command = f'''$signature = @"
[DllImport("uxtheme.dll", CharSet = CharSet.Auto)]
public static extern int SetSystemVisualStyle(string pszFilename, string pszColor, string pszSize, int dwReserved);
"@

$uxtheme = Add-Type -MemberDefinition $signature -Name SysTheme -Namespace Win32Functions -PassThru
$uxtheme::SetSystemVisualStyle("{theme_path}", $null, $null, 0)'''
        
        result = subprocess.run(["powershell", "-Command", command], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"Theme '{theme_path}' applied succesfully.")
            return True
        else:
            print(f"Error applying theme: {result.stderr}")
            
            command = f'start-process -filepath "{theme_path}"; timeout /t 02; taskkill /im systemsettings.exe /f'
            subprocess.run(["powershell", "-Command", command], check=True)
            return True
            
    except Exception as e:
        print(f"Error applying theme: {e}")

        try:
            command = f'start-process -filepath "{theme_path}"; timeout /t 02; taskkill /im systemsettings.exe /f'
            subprocess.run(["powershell", "-Command", command], check=True)
            return True
        except Exception as e2:
            print(f"Fallback also failed: {e2}")
            return False

def get_current_theme_path():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes", 0, winreg.KEY_READ)
        current_theme, _ = winreg.QueryValueEx(key, "CurrentTheme")
        winreg.CloseKey(key)
        return current_theme
    except Exception as e:
        print("Error reading log: ", e)
        return None

os.makedirs(basePath, exist_ok=True)

# Profile management functions

def get_profiles():
    return [f.replace(".reg", "") for f in os.listdir(basePath) if f.endswith(".reg")]

def get_active_profile():
    if os.path.exists(tempMarkerFile):
        return "temp"
        
    if os.path.exists(profileFile):
        with open(profileFile, "r") as f:
            return f.readline().strip()
    return "default" # if doesn't exist return default

def set_active_profile(profile):
    # if the profile is "temp", create a marker file
    if profile == "temp":
        with open(tempMarkerFile, "w") as f:
            f.write("temporary desktop active")

    elif os.path.exists(tempMarkerFile):
        # if we are switching from temp to another profile, remove the marker
        os.remove(tempMarkerFile)
    
    # save profile
    with open(profileFile, "w") as f:
        f.write(profile)

def create_toast_notification(message, duration=3):
    toast = ctk.CTkToplevel()
    toast.attributes("-topmost", True)
    toast.overrideredirect(True)
    toast.configure(fg_color=ACCENT_COLOR)

    width = 300
    height = 50
    screen_width = toast.winfo_screenwidth()
    screen_height = toast.winfo_screenheight()
    x = screen_width - width - 20
    y = screen_height - height - 60
    
    toast.geometry(f"{width}x{height}+{x}+{y}")
    
    ctk.CTkLabel(toast, text=message, font=ctk.CTkFont(size=14), text_color="white").pack(expand=True)
    
    def close_toast():
        time.sleep(duration)
        toast.destroy()
    
    threading.Thread(target=close_toast, daemon=True).start()
    return toast

def save_layout(profile=""): 

    if profile == "temp": # we don't need to save the layout for the temp profile
        return
        
    ####### theme #######
    try:
        activeThemePath = get_current_theme_path()
        if activeThemePath is None:
            activeThemePath = r"C:\WINDOWS\resources\Themes\themeD.theme" # default theme
        sht.copy(activeThemePath, fr"{basePath}/{profile}.theme")

        lines = []
        
        profileConfigurationFilePath = ""

        if profile != "default":
            profileConfigurationFilePath = f"{basePath}/{profile}_desktop.txt"
            if os.path.exists(profileConfigurationFilePath):
                with open(profileConfigurationFilePath, "r") as f:
                    lines = f.readlines() 
        else:
            profileConfigurationFilePath = f"{basePath}/desktop.txt"
            if not os.path.exists(profileConfigurationFilePath):
                with open(profileConfigurationFilePath, "w") as f:
                    f.write(defaultDesktop)
            with open(profileConfigurationFilePath, "r") as f:
                lines = f.readlines()

        with open(profileConfigurationFilePath, "w") as f:
            f.writelines(lines)
        print(lines)    
        print(profileConfigurationFilePath)

    except Exception as e:
        print(f"保存主题时出错: {e}")

    ######################## 
    # get the icons layout file from the registry
    if profile == "":
        profile = profile_var.get()
    file_path = f'{basePath}/{profile}.reg'
    print("正在保存注册表...")
    command = f'reg export "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\Shell\\Bags\\1\\Desktop" "{file_path}" /y'
    os.system(command)
    create_toast_notification(f"配置 '{profile}' 的布局已保存")

def update_desktop_registry(new_desktop):
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Desktop", 0, winreg.REG_EXPAND_SZ, new_desktop.replace('/', "\\"))
            print("Registry updated successfully.")
            return True
    except Exception as e:
        print(f"Error updating registry: {e}")
        return False


def restore_layout():
    """ 恢复选中配置的桌面布局 """
    profile = profile_var.get()
    file_path = f'{basePath}/{profile}.reg'
    desktop_path_file = f"{basePath}/{profile}_desktop.txt"
    print(desktop_path_file)
    
    if os.path.exists(file_path):
        print("正在导入注册表...")
        os.system(f'reg import "{file_path}"')
        
        if os.path.exists(desktop_path_file):
            with open(desktop_path_file, "r") as f:
                new_desktop = f.readline().strip()
        else:
            new_desktop = defaultDesktop   
            
        if update_desktop_registry(new_desktop):
            restart_explorer()
            create_toast_notification(f"配置 '{profile}' 的布局已恢复")
        else:
            messagebox.showwarning("错误", "无法更新注册表。")
    else:
        messagebox.showwarning("错误", f"配置 '{profile}' 没有保存的布局")

def restart_explorer():
    if 'status_label' in globals():
        status_label.configure(text="正在重启资源管理器...")
        root.update()
    
    os.system("taskkill /f /im explorer.exe")
    time.sleep(1)
    os.system("start explorer.exe")
    
    if 'status_label' in globals():
        status_label.configure(text="资源管理器重启成功")
        root.after(3000, lambda: status_label.configure(text=""))

def create_profile():
    nuovo_profilo = profile_entry.get().strip() # new profile name
    if not nuovo_profilo:
        messagebox.showwarning("错误", "请输入配置名称")
        return
        
    if nuovo_profilo == "temp":
        messagebox.showwarning("保留名称", "'temp' 是临时配置的保留名称，请选择其他名称。")
        return
        
    if nuovo_profilo in get_profiles(): # check if the name is already used
        result = messagebox.askyesno("配置已存在", f"配置 '{nuovo_profilo}' 已存在。是否覆盖？")
        if not result:
            return
    
    desktop_path = filedialog.askdirectory(title="选择此配置的桌面文件夹") or defaultDesktop

    with open(f"{basePath}/{nuovo_profilo}.reg", "w") as f:
        f.write("")  # Create a empty file
    
    with open(f"{basePath}/{nuovo_profilo}_desktop.txt", "w") as f:
        f.write(desktop_path)  # save the new desktop path
        
    # 
    currentTheme = get_current_theme_path()
    if currentTheme is None:
        currentTheme = r"C:\WINDOWS\resources\Themes\themeD.theme"
    sht.copy(currentTheme, fr"{basePath}/{nuovo_profilo}.theme")

    update_profiles()
    profile_var.set(nuovo_profilo)
    change_profile(nuovo_profilo)
    create_toast_notification(f"配置 '{nuovo_profilo}' 创建成功！")
    profile_entry.delete(0, 'end') 
    updateTrayIcon()

# ==================== 桌面图标隐藏/显示功能 ====================

def set_desktop_icons_visibility(hidden=True):
    """
    通过Windows注册表设置桌面图标的显示/隐藏状态
    
    参数:
        hidden (bool): True表示隐藏桌面图标，False表示显示桌面图标
    
    返回:
        bool: 操作是否成功
    """
    try:
        # 打开注册表项：HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
            # HideIcons 值：1 = 隐藏图标，0 = 显示图标
            winreg.SetValueEx(key, "HideIcons", 0, winreg.REG_DWORD, 1 if hidden else 0)
        
        # 发送系统消息通知资源管理器刷新设置，无需重启explorer
        # 使用SHChangeNotify通知系统设置已更改
        import ctypes
        # SHCNE_ASSOCCHANGED = 0x08000000，强制刷新图标关联
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
        
        return True
    except Exception as e:
        print(f"设置桌面图标可见性时出错: {e}")
        return False

def get_desktop_icons_visibility():
    """
    获取当前桌面图标的显示状态
    
    返回:
        bool: True表示图标当前为隐藏状态，False表示显示状态
    """
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, "HideIcons")
            return value == 1
    except Exception as e:
        print(f"读取桌面图标状态时出错: {e}")
        return False

def toggle_desktop_icons_from_tray(hidden):
    """
    从托盘菜单切换桌面图标显示状态
    
    参数:
        hidden (bool): 是否隐藏图标
    """
    current_state = get_desktop_icons_visibility()
    
    # 避免重复操作：如果当前状态已经是目标状态，则给出提示
    if current_state == hidden:
        status_text = "已隐藏" if current_state else "已显示"
        create_toast_notification(f"桌面图标当前{status_text}，无需重复操作", duration=3)
        return
    
    if set_desktop_icons_visibility(hidden):
        status_text = "已隐藏" if hidden else "已显示"
        create_toast_notification(f"桌面图标{status_text}", duration=3)
    else:
        create_toast_notification("操作失败，请检查权限", duration=3)

# ==================== 配置文件备注功能 ====================

def get_profile_note_path(profile_name):
    """
    获取配置文件备注文件的存储路径
    
    参数:
        profile_name (str): 配置文件名称
    
    返回:
        str: 备注文件的完整路径
    """
    return f"{basePath}/{profile_name}_note.txt"

def get_profile_note(profile_name):
    """
    读取指定配置文件的备注内容
    
    参数:
        profile_name (str): 配置文件名称
    
    返回:
        str: 备注内容，如果没有备注则返回空字符串
    """
    note_path = get_profile_note_path(profile_name)
    if os.path.exists(note_path):
        try:
            with open(note_path, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception as e:
            print(f"读取备注文件时出错: {e}")
    return ""

def save_profile_note(profile_name, note_content):
    """
    保存配置文件的备注内容
    
    参数:
        profile_name (str): 配置文件名称
        note_content (str): 备注内容（最多100字）
    
    返回:
        bool: 操作是否成功
    """
    try:
        # 限制备注长度为100字
        note_content = note_content.strip()[:100]
        note_path = get_profile_note_path(profile_name)
        with open(note_path, "w", encoding="utf-8") as f:
            f.write(note_content)
        return True
    except Exception as e:
        print(f"保存备注文件时出错: {e}")
        return False

def edit_profile_note_ui(profile_name=None, duration=60):
    """
    显示编辑配置文件备注的输入框界面
    
    参数:
        profile_name (str): 配置文件名称，如果为None则使用当前选中的配置
        duration (int): 窗口自动关闭时间（秒）
    """
    # 如果没有指定配置文件，使用当前选中的配置
    if profile_name is None:
        try:
            profile_name = profile_var.get()
        except:
            create_toast_notification("请先选择一个配置文件", duration=3)
            return
    
    # 读取现有备注
    current_note = get_profile_note(profile_name)
    
    # 创建输入窗口
    note_window = ctk.CTkToplevel()
    note_window.attributes("-topmost", True)
    note_window.overrideredirect(True)
    note_window.configure(fg_color=ACCENT_COLOR)
    
    width = 400
    height = 200
    screen_width = note_window.winfo_screenwidth()
    screen_height = note_window.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    note_window.geometry(f"{width}x{height}+{x}+{y}")
    
    # 关闭按钮
    canvas = tk.Canvas(note_window, width=24, height=24, highlightthickness=0, bg=ACCENT_COLOR, bd=0)
    canvas.place(x=width - 30, y=6)
    canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5, fill=ACCENT_COLOR)
    line_width = 1.5
    canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    
    def close_window(event=None):
        note_window.destroy()
    
    canvas.bind("<Button-1>", close_window)
    
    # 标题
    ctk.CTkLabel(
        note_window, 
        text=f"编辑备注 - {profile_name}", 
        font=ctk.CTkFont(size=14), 
        text_color="white"
    ).pack(pady=(15, 5))
    
    # 字数提示
    count_label = ctk.CTkLabel(
        note_window, 
        text=f"已输入: {len(current_note)}/100 字", 
        font=ctk.CTkFont(size=10), 
        text_color="white"
    )
    count_label.pack()
    
    # 文本输入框
    note_text = tk.Text(
        note_window, 
        bg="#6aa2d3", 
        fg="white",
        border=0,
        height=4,
        width=40,
        font=("Microsoft YaHei", 10),
        wrap=tk.WORD
    )
    note_text.pack(pady=10, padx=20)
    note_text.insert("1.0", current_note)
    
    # 更新字数统计
    def update_count(event=None):
        content = note_text.get("1.0", "end-1c")
        count = len(content)
        if count > 100:
            # 如果超过100字，截断内容
            note_text.delete("1.0", "end")
            note_text.insert("1.0", content[:100])
            count = 100
        count_label.configure(text=f"已输入: {count}/100 字")
    
    note_text.bind("<KeyRelease>", update_count)
    
    def save_and_close():
        content = note_text.get("1.0", "end-1c").strip()
        if save_profile_note(profile_name, content):
            create_toast_notification(f"配置文件 '{profile_name}' 的备注已保存", duration=3)
            # 刷新界面显示
            update_profile_info()
        else:
            create_toast_notification("保存备注失败", duration=3)
        note_window.destroy()
    
    # 保存按钮
    ctk.CTkButton(
        note_window,
        text="保存备注",
        border_color="white",
        border_width=2,
        fg_color=ACCENT_COLOR,
        command=save_and_close
    ).pack(pady=5)
    
    # 自动关闭
    def auto_close():
        time.sleep(duration)
        if note_window.winfo_exists():
            note_window.destroy()
    
    threading.Thread(target=auto_close, daemon=True).start()

def create_profile_ui(duration=30):
    create_profile_w = ctk.CTkToplevel()
    create_profile_w.attributes("-topmost", True)
    create_profile_w.overrideredirect(True)
    create_profile_w.configure(fg_color=ACCENT_COLOR)

    width = 300
    height = 100
    screen_width = create_profile_w.winfo_screenwidth()
    screen_height = create_profile_w.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    create_profile_w.geometry(f"{width}x{height}+{x}+{y}")

    # Canvas for draw the X on the circle
    canvas = tk.Canvas(create_profile_w, width=24, height=24, highlightthickness=0, bg=ACCENT_COLOR, bd=0)
    canvas.place(x=width - 30, y=6)

    # Draw a circle with white border
    canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5, fill=ACCENT_COLOR)

    # white X
    line_width = 1.5
    canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)

    def close_create_profile_w(event=None):
        create_profile_w.destroy()

    canvas.bind("<Button-1>", close_create_profile_w)

    # hover effect for the close button
    def on_enter(event):
        canvas.delete("all")
        canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5)#, fill="#ff3333")
        canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
        canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    
    def on_leave(event):
        canvas.delete("all")
        canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5, fill=ACCENT_COLOR)
        canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
        canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)

    # Bind per hover
    canvas.bind("<Enter>", on_enter)
    canvas.bind("<Leave>", on_leave)

    ctk.CTkLabel(create_profile_w, text="创建配置文件", font=ctk.CTkFont(size=14), text_color="white").pack(expand=True)
    profileName = tk.Entry(create_profile_w, bg="#6aa2d3", border=0)
    profileName.pack(expand=True)
    ctk.CTkButton(
        create_profile_w,
        text="创建",
        border_color="white",
        border_width=2,
        fg_color=ACCENT_COLOR,
        command=lambda: create_profile_from_tray(profileName.get().strip(), create_profile_w)
    ).pack(expand=True)
    
    # automatic close
    def auto_close():
        time.sleep(duration)
        if create_profile_w.winfo_exists():
            create_profile_w.destroy()
    
    threading.Thread(target=auto_close, daemon=True).start()
    create_profile_w.mainloop()

def create_profile_from_tray(profileName, ui):
    ui.destroy()
    new_profile = profileName
    if not new_profile:
        messagebox.showwarning("错误", "请输入配置名称")
        return
        
    if new_profile == "temp":
        messagebox.showwarning("保留名称", "'temp' 是临时配置的保留名称，请选择其他名称。")
        return
        
    if new_profile in get_profiles():
        result = messagebox.askyesno("配置已存在", f"配置 '{new_profile}' 已存在。是否覆盖？")
        if not result:
            return
    
    desktop_path = filedialog.askdirectory(title="选择此配置的桌面文件夹") or defaultDesktop

    with open(f"{basePath}/{new_profile}.reg", "w") as f:
        f.write("")  # Create an empty file
    
    with open(f"{basePath}/{new_profile}_desktop.txt", "w") as f:
        f.write(desktop_path)  # Save the new desktop path
        
    currentTheme = get_current_theme_path()
    if currentTheme is None:
        currentTheme = r"C:\WINDOWS\resources\Themes\themeD.theme"
    sht.copy(currentTheme, fr"{basePath}/{new_profile}.theme")

    update_profiles()
    change_profile(new_profile)
    create_toast_notification(f"配置 '{new_profile}' 创建成功！")
    updateTrayIcon()

def updateTrayIcon():
    try:
        tray_icon.menu = create_tray_menu()
    except Exception as e:
        print(f"Error updating tray icon: {e}")

def load_profile():

    active_profile = get_active_profile()
    profile = profile_var.get() # get the selected profile from the combobox
    
    # if the profile is "temp", we don't need to save the layout
    if active_profile != "temp" and active_profile != profile:
        save_layout(active_profile)
    
    if active_profile == "temp":
        clean_temp_profile()
    
    set_active_profile(profile)
    restore_layout()

    themePath = fr"{basePath}/{profile}.theme"
    if not os.path.exists(themePath):
        themePath = get_current_theme_path()
    if themePath and os.path.exists(themePath):
        apply_theme(themePath)
    
    status_label.configure(text=f"配置 '{profile}' 加载成功！")
    root.after(3000, lambda: status_label.configure(text=""))
    updateTrayIcon()

def delete_profile():

    profile_to_delete = profile_var.get()
    if profile_to_delete == "default":
        messagebox.showwarning("错误", "不能删除默认配置！")
        return
        
    if profile_to_delete == "temp":
        messagebox.showwarning("错误", "不能删除临时配置！加载其他配置时会自动删除。")
        return
    
    if profile_to_delete == get_active_profile():
        result = messagebox.askyesno("注意", "您即将删除当前激活的配置，是否继续？")
        if not result:
            return
    
    result = messagebox.askyesno("确认", f"确定要删除配置 '{profile_to_delete}' 吗？")
    if not result:
        return

    try:
        os.remove(f"{basePath}/{profile_to_delete}.reg")
        os.remove(f"{basePath}/{profile_to_delete}_desktop.txt")
        if os.path.exists(f"{basePath}/{profile_to_delete}.theme"):
            os.remove(f"{basePath}/{profile_to_delete}.theme")
        # 同时删除备注文件
        if os.path.exists(f"{basePath}/{profile_to_delete}_note.txt"):
            os.remove(f"{basePath}/{profile_to_delete}_note.txt")
    except FileNotFoundError as e:
        print(f"删除时未找到文件: {e}")
    
    # 如果删除的是当前激活的配置，切换到默认配置
    if profile_to_delete == get_active_profile():
        set_active_profile("default")
    
    update_profiles()
    create_toast_notification(f"配置 '{profile_to_delete}' 已删除！")
    updateTrayIcon()

def rename_profile(profile, newName, ui):
    ui.destroy()
    try:
        new_name_safe = newName.replace(" ", "_")
        os.rename(f"{basePath}/{profile}.reg", f"{basePath}/{new_name_safe}.reg")
        os.rename(f"{basePath}/{profile}_desktop.txt", f"{basePath}/{new_name_safe}_desktop.txt")
        os.rename(f"{basePath}/{profile}.theme", f"{basePath}/{new_name_safe}.theme")
        # 同时重命名备注文件（如果存在）
        note_path = f"{basePath}/{profile}_note.txt"
        if os.path.exists(note_path):
            os.rename(note_path, f"{basePath}/{new_name_safe}_note.txt")
    except Exception as e:
        print(e)
    updateTrayIcon()

    import json

    with open("profiles.json", "r") as f:
        data = json.load(f)

    
    if profile in data:
        data[newName] = data[profile]
        del data[profile]      
    else:
        print(f"配置 '{profile}' 未找到。")

    # 保存JSON文件
    with open("profiles.json", "w") as f:
        json.dump(data, f, indent=2)

def rename_profile_ui(duration=30, profile=""):
    if profile == "":
        try:
            profile = profile_var.get()
            print(profile)
        except:
            return
    create_profile_w = ctk.CTkToplevel()
    create_profile_w.attributes("-topmost", True)
    create_profile_w.overrideredirect(True)
    create_profile_w.configure(fg_color=ACCENT_COLOR)

    width = 300
    height = 100
    screen_width = create_profile_w.winfo_screenwidth()
    screen_height = create_profile_w.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    create_profile_w.geometry(f"{width}x{height}+{x}+{y}")

    canvas = tk.Canvas(create_profile_w, width=24, height=24, highlightthickness=0, bg=ACCENT_COLOR, bd=0)
    canvas.place(x=width - 30, y=6)

    canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5, fill=ACCENT_COLOR)

    line_width = 1.5
    canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)

    def close_create_profile_w(event=None):
        create_profile_w.destroy()

    canvas.bind("<Button-1>", close_create_profile_w)

    def on_enter(event):
        canvas.delete("all")
        canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5)#, fill="#ff3333")
        canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
        canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)
    
    def on_leave(event):
        canvas.delete("all")
        canvas.create_oval(2, 2, 22, 22, outline="white", width=1.5, fill=ACCENT_COLOR)
        canvas.create_line(8, 8, 16, 16, fill="white", width=line_width, capstyle=tk.ROUND)
        canvas.create_line(16, 8, 8, 16, fill="white", width=line_width, capstyle=tk.ROUND)

    canvas.bind("<Enter>", on_enter)
    canvas.bind("<Leave>", on_leave)

    ctk.CTkLabel(create_profile_w, text=f"重命名配置 - {profile}", font=ctk.CTkFont(size=14), text_color="white").pack(expand=True)
    profileName = tk.Entry(create_profile_w, bg="#6aa2d3", border=0)
    profileName.pack(expand=True)
    ctk.CTkButton(
        create_profile_w,
        text="重命名",
        border_color="white",
        border_width=2,
        fg_color=ACCENT_COLOR,
        command=lambda: rename_profile(profile, profileName.get().strip(), create_profile_w)
    ).pack(expand=True)
    
    def auto_close():
        time.sleep(duration)
        if create_profile_w.winfo_exists():
            create_profile_w.destroy()
    
    threading.Thread(target=auto_close, daemon=True).start()
    create_profile_w.mainloop()

def delete_specific_profile(profile):
    profile_to_delete = profile
    if profile_to_delete == "default":
        messagebox.showwarning("错误", "不能删除默认配置！")
        return
        
    if profile_to_delete == "temp":
        messagebox.showwarning("错误", "不能删除临时配置！")
        return
    
    if profile_to_delete == get_active_profile():
        result = messagebox.askyesno("注意", "您即将删除当前激活的配置，是否继续？")
        if not result:
            return
    
    result = messagebox.askyesno("确认", f"确定要删除配置 '{profile_to_delete}' 吗？")
    if not result:
        return

    try:
        os.remove(f"{basePath}/{profile_to_delete}.reg")
        os.remove(f"{basePath}/{profile_to_delete}_desktop.txt")
        if os.path.exists(f"{basePath}/{profile_to_delete}.theme"):
            os.remove(f"{basePath}/{profile_to_delete}.theme")
        # 同时删除备注文件
        if os.path.exists(f"{basePath}/{profile_to_delete}_note.txt"):
            os.remove(f"{basePath}/{profile_to_delete}_note.txt")
    except FileNotFoundError as e:
        print(f"删除时未找到文件: {e}")
    
    # if the deleted profile was the active one, switch to default profile
    if profile_to_delete == get_active_profile():
        set_active_profile("default")
    
    update_profiles()
    create_toast_notification(f"Profile '{profile_to_delete}' deleted!")
    updateTrayIcon()


def update_profiles(): # update the list of profiles in the UI
    profili = get_profiles()
    if "default" not in profili:
        profili.append("default")

    if "default" in profili:
        profili.remove("default")
        profili = ["default"] + profili
    
    active = get_active_profile()
    if active == "temp" and "temp" not in profili:
        profili = ["temp"] + profili
    elif "temp" in profili and active != "temp":
        profili.remove("temp")

    # update the combobox with the profiles
    for widget in profiles_frame.winfo_children():
        widget.destroy()
    
    for profile in profili:
        is_active = profile == active
        
        # special color for the temporary profile
        if profile == "temp":
            fg_color = TEMP_COLOR if is_active else "transparent"
            hover_color = "#e76f51"
        else:
            fg_color = PRIMARY_COLOR if is_active else "transparent"
            hover_color = ACCENT_COLOR
        
        profile_btn = ctk.CTkButton(
            profiles_frame, 
            text=profile, 
            fg_color=fg_color,
            hover_color=hover_color,
            command=lambda p=profile: change_profile(p)
        )
        profile_btn.pack(side="left", padx=5, pady=5)
    
    # update the label
    profile_var.set(active)
    change_profile(active)

def change_profile(profile): # update the interface when a profile is selected
    profile_var.set(profile)
    
    # update the label with the selected profile
    profile_label.configure(text=f"当前配置: {profile}")
    
    # load the profile information
    try:
        desktop_path = defaultDesktop
        if profile != "default":
            desktop_path_file = f"{basePath}/{profile}_desktop.txt"
            if os.path.exists(desktop_path_file):
                with open(desktop_path_file, "r") as f:
                    desktop_path = f.readline().strip()
        
        info_label.configure(text=f"桌面文件夹: {desktop_path}")
        
        # 加载并显示备注
        note_content = get_profile_note(profile)
        if note_content:
            note_label.configure(text=f"备注: {note_content}")
            note_label.pack(pady=2)
        else:
            note_label.configure(text="")
            note_label.pack_forget()
        
        # disable the delete button for default and temp profiles
        if profile in ["default", "temp"]:
            delete_button.configure(state="disabled")
            edit_note_button.configure(state="disabled")
        else:
            delete_button.configure(state="normal")
            edit_note_button.configure(state="normal")
        
        if profile == "temp":
            temp_label.configure(text="当前为临时配置")
            temp_label.pack(before=info_label, pady=5)
        else:
            temp_label.pack_forget()
            
    except Exception as e:
        print(f"加载配置信息时出错: {e}")
        info_label.configure(text="无法加载配置信息")
    updateTrayIcon()

def update_profile_info():
    """刷新当前配置的信息显示（用于备注更新后刷新界面）"""
    try:
        current_profile = profile_var.get()
        change_profile(current_profile)
    except Exception as e:
        print(f"刷新配置信息时出错: {e}")

def open_temporary_desktop(folder_path=None):
    # 保存当前布局
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    
    if folder_path is None:
        desktop_path = filedialog.askdirectory(title="选择要作为临时桌面的文件夹")
        if not desktop_path:
            return  # 用户取消了对话框
    else:
        desktop_path = folder_path
    
    # 保存临时桌面路径
    with open(f"{basePath}/temp_desktop.txt", "w") as f:
        f.write(desktop_path)  # 保存新的桌面路径
    
    set_active_profile("temp")
    
    # 更新注册表
    if update_desktop_registry(desktop_path):
        restart_explorer()
        create_toast_notification(f"临时桌面已激活: {os.path.basename(desktop_path)}")
        
        # 更新界面
        if 'root' in globals():
            update_profiles()
            change_profile("temp")
    else:
        if 'messagebox' in globals():
            messagebox.showerror("错误", "无法更新系统注册表")
        else:
            print("错误: 无法更新系统注册表")

def reset_desktop_to_default():
    # 保存当前布局
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    
    set_active_profile("default")
    
    # 更新注册表
    if update_desktop_registry(defaultDesktop):
        restart_explorer()
        create_toast_notification("默认桌面已恢复")
        
        # 更新界面
        update_profiles()
        change_profile("default")
    else:
        messagebox.showerror("错误", "无法更新系统注册表")

def check_temp_profile(): # 启动时检查是否有临时配置处于激活状态
    if os.path.exists(tempMarkerFile):
        result = messagebox.askyesno(
            "检测到临时配置", 
            "检测到上次会话中激活的临时配置。\n"
            "是否恢复默认配置？"
        )
        if result:
            os.remove(tempMarkerFile)
            set_active_profile("default")
            update_desktop_registry(defaultDesktop)
            restart_explorer()
            return "default"
    return get_active_profile()

# functions for the tray icon
def show_window():
    root.after(0, root.deiconify)
    root.lift()

def hide_window():
    root.withdraw()
    
def exit_app():
    if tray_icon:
        tray_icon.stop()
    root.destroy()
    sys.exit()
    

def create_tray_menu():
    profiles = get_profiles()
    active_profile = get_active_profile()
    
    # 获取当前桌面图标状态
    icons_hidden = get_desktop_icons_visibility()

    menu_items = []

    menu_items.append(pystray.MenuItem(f"当前配置: {active_profile}", None, enabled=False))
    menu_items.append(pystray.MenuItem("打开管理器", show_window))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(pystray.MenuItem("创建配置", create_profile_ui))
    
    # "切换配置" 按钮，包含配置文件列表
    profile_items = []
    for profile in profiles:
        # 切换配置文件函数
        def create_profile_switcher(p):
            def switch_profile():
                current = get_active_profile()
                if current != "temp":
                    save_layout(current)
                
                set_active_profile(p)
                profile_var.set(p)
                
                file_path = f'{basePath}/{p}.reg'
                desktop_path_file = f"{basePath}/{p}_desktop.txt"
                
                if os.path.exists(file_path):
                    os.system(f'reg import "{file_path}"')
                    
                    if os.path.exists(desktop_path_file):
                        with open(desktop_path_file, "r") as f:
                            new_desktop = f.readline().strip()
                    else:
                        new_desktop = defaultDesktop
                        
                    if update_desktop_registry(new_desktop):
                        restart_explorer()
                        create_toast_notification(f"配置 '{p}' 已加载")
                        
                        # 重新加载托盘菜单以显示更改
                        tray_icon.menu = create_tray_menu()
                                        
                    themePath = fr"{basePath}/{p}.theme"
                    if not os.path.exists(themePath):
                        themePath = get_current_theme_path()
                    if themePath and os.path.exists(themePath):
                        apply_theme(themePath)

                    
            return switch_profile
        
        # 获取该配置的备注信息
        profile_note = get_profile_note(profile)
        note_display = f" - {profile_note[:15]}..." if profile_note and len(profile_note) > 15 else (f" - {profile_note}" if profile_note else "")
        
        def eliminaProfile(profile):
            def deleteProfile():
                delete_specific_profile(profile)
            return deleteProfile
            
        def rinominaProfile(profile):
            def rinominaProfilo():
                rename_profile_ui(profile=profile)
            return rinominaProfilo    
        
        def goToDir(profile):
            def openFolder():
                desktop_path_file = f"{basePath}/{profile}_desktop.txt"
                if os.path.exists(desktop_path_file):
                    with open(desktop_path_file, "r") as f:
                        new_desktop = f.readline().strip()
                        os.startfile(new_desktop)
            return openFolder
        
        # 编辑备注函数
        def editNoteProfile(profile):
            def editNote():
                edit_profile_note_ui(profile_name=profile)
            return editNote
        
        optionProfile = [
            pystray.MenuItem("加载", create_profile_switcher(profile)), 
            pystray.MenuItem("删除", eliminaProfile(profile)), 
            pystray.MenuItem("重命名", rinominaProfile(profile)), 
            pystray.MenuItem("编辑备注", editNoteProfile(profile)),
            pystray.MenuItem("打开配置文件夹", goToDir(profile))
        ]

        profile_items.append(pystray.MenuItem(
            f"{profile}{note_display}", 
            pystray.Menu(*optionProfile),
            checked=lambda item, p=profile: get_active_profile() == p,
            radio=True
        ))
    
    menu_items.append(pystray.MenuItem("配置文件", pystray.Menu(*profile_items)))
    menu_items.append(pystray.Menu.SEPARATOR)
    
    # 桌面图标控制菜单
    icon_menu_items = [
        pystray.MenuItem("隐藏桌面图标", lambda: toggle_desktop_icons_from_tray(True), checked=lambda item: icons_hidden),
        pystray.MenuItem("显示桌面图标", lambda: toggle_desktop_icons_from_tray(False), checked=lambda item: not icons_hidden),
    ]
    menu_items.append(pystray.MenuItem("桌面图标", pystray.Menu(*icon_menu_items)))
    menu_items.append(pystray.Menu.SEPARATOR)
    
    # 为当前激活配置添加编辑备注选项
    if active_profile and active_profile != "temp":
        menu_items.append(pystray.MenuItem("编辑当前配置备注", lambda: edit_profile_note_ui(profile_name=active_profile)))
        menu_items.append(pystray.Menu.SEPARATOR)
    
    menu_items.append(pystray.MenuItem("临时桌面", lambda: (show_window(), open_temporary_desktop())))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(pystray.MenuItem("退出", exit_app))
    
    return pystray.Menu(*menu_items)

def setup_tray_icon():
    icon_image = Image.open('icon.ico')
    # create the tray icon
    icon = pystray.Icon(
        "DesktopProfileManager",
        icon_image,
        "Desktop Profile Manager",
        menu=create_tray_menu()
    )
    return icon

def minimize_to_tray():
    root.withdraw()  # hide the window
    create_toast_notification("Desktop Profile Manager is still running in tray", duration=5)

def clean_temp_profile(): # clean up the files of the temp profile
    temp_files = [
        f"{basePath}/temp.reg",
        f"{basePath}/temp_desktop.txt",
        f"{basePath}/temp.theme",
        tempMarkerFile
    ]
    
    for file_path in temp_files:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                print(f"Removed temporary file: {file_path}")
            except Exception as e:
                print(f"Error removing file {file_path}: {e}")

def register_context_menu(): 
    # 通过此功能，在文件夹上点击鼠标右键时
    # 会出现从该文件夹创建配置（/临时配置）的选项
    try:
        # 获取可执行文件路径
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
            exe_path = os.path.abspath(exe_path)
            print(f"找到可执行文件: {exe_path}")
            
        else: # 如果不是编译版本，需要脚本路径
            # Python 脚本
            exe_path = sys.argv[0]
            exe_path = f'"{sys.executable}" "{os.path.abspath(exe_path)}"'
            print(f"找到脚本: {exe_path}")

        # 将文件夹作为临时配置打开的选项
        temp_key = winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop")
        winreg.SetValueEx(temp_key, "", 0, winreg.REG_SZ, "作为临时桌面打开")
        winreg.SetValueEx(temp_key, "Icon", 0, winreg.REG_SZ, exe_path)
        temp_cmd_key = winreg.CreateKey(temp_key, "command")
        winreg.SetValueEx(temp_cmd_key, "", 0, winreg.REG_SZ, f'{exe_path} --temp "%1"')
        
        # 创建新配置的选项
        new_key = winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile")
        winreg.SetValueEx(new_key, "", 0, winreg.REG_SZ, "创建桌面配置")
        winreg.SetValueEx(new_key, "Icon", 0, winreg.REG_SZ, exe_path)
        new_cmd_key = winreg.CreateKey(new_key, "command")
        winreg.SetValueEx(new_cmd_key, "", 0, winreg.REG_SZ, f'{exe_path} --new "%1"')
        
        print("右键菜单选项注册成功。")
        return True
    except Exception as e:
        print(f"注册右键菜单时出错: {e}")
        return False

def unregister_context_menu(): # 移除右键菜单选项
    try:
        # 从注册表中删除键
        try:
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop\command")
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop")
        except Exception as e:
            print(f"提示: {e}")
            
        try:
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile\command")
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile")
        except Exception as e:
            print(f"提示: {e}")
        
        print("右键菜单选项移除成功。")
        return True
    except Exception as e:
        print(f"移除右键菜单时出错: {e}")
        return False

def create_new_profile_from_folder(folder_path):
    """使用指定文件夹作为桌面创建新配置"""
    # 获取文件夹名称作为配置名称
    folder_name = os.path.basename(folder_path)
    profile_name = f"{folder_name}_profile"
    
    # 创建配置
    with open(f"{basePath}/{profile_name}.reg", "w") as f:
        f.write("")
    
    with open(f"{basePath}/{profile_name}_desktop.txt", "w") as f:
        f.write(folder_path)  # 保存桌面路径
        
    currentTheme = get_current_theme_path()
    if currentTheme is None:
        currentTheme = r"C:\WINDOWS\resources\Themes\themeD.theme"
    sht.copy(currentTheme, fr"{basePath}/{profile_name}.theme")
    
    # 保存当前布局
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    else:
        clean_temp_profile()
    
    # 设置新配置
    set_active_profile(profile_name)
    
    # 更新注册表
    if update_desktop_registry(folder_path):
        restart_explorer()
        create_toast_notification(f"新配置 '{profile_name}' 已创建并激活！")
    else:
        print("错误: 无法更新注册表")

def process_command_line():
    if len(sys.argv) > 1:
        if sys.argv[1] == "--temp" and len(sys.argv) > 2:
            folder_path = sys.argv[2]
            open_temporary_desktop(folder_path)
            sys.exit(0)
            
        elif sys.argv[1] == "--new" and len(sys.argv) > 2:
            folder_path = sys.argv[2]
            create_new_profile_from_folder(folder_path)
            sys.exit(0)
            
        elif sys.argv[1] == "--register":
            if register_context_menu():
                print("右键菜单注册成功。")
            else:
                print("注册右键菜单时出错。")
            sys.exit(0)
            
        elif sys.argv[1] == "--unregister":
            if unregister_context_menu():
                print("右键菜单移除成功。")
            else:
                print("移除右键菜单时出错。")
                sys.exit(0)

# check if there are commands at the start
process_command_line()

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

root = ctk.CTk()
root.title("桌面配置管理器")
root.geometry("700x500")
root.minsize(600, 400)
try:
    root.iconbitmap("./icon.ico")
except:
    print("未找到图标文件")

root.protocol("WM_DELETE_WINDOW", minimize_to_tray)

opacity.set(root, 0.95)

profile_var = ctk.StringVar()

# Principal Layout 
main_frame = ctk.CTkFrame(root)
main_frame.pack(fill="both", expand=True, padx=10, pady=10)

# Header
header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
header_frame.pack(fill="x", pady=(0, 10))

title_label = ctk.CTkLabel(header_frame, text="桌面配置管理器", font=ctk.CTkFont(size=24, weight="bold"))
title_label.pack(side="left", padx=10)

"""# Aggiungi pulsante per minimizzare nel tray
tray_button = ctk.CTkButton(
    header_frame,
    text="Minimizza nel Tray",
    command=minimize_to_tray,
    fg_color=ACCENT_COLOR,
    hover_color=PRIMARY_COLOR,
    width=150
)
tray_button.pack(side="right", padx=10)"""

# 可用配置文件
profiles_label = ctk.CTkLabel(main_frame, text="可用配置文件:", font=ctk.CTkFont(size=16))
profiles_label.pack(anchor="w", padx=10, pady=(5, 0))

profiles_container = ctk.CTkFrame(main_frame)
profiles_container.pack(fill="x", padx=10, pady=5)

profiles_frame = ctk.CTkFrame(profiles_container, fg_color=("#e0e0e0", "#333333"))
profiles_frame.pack(fill="x", padx=5, pady=5)

# 配置文件信息框架
content_frame = ctk.CTkFrame(main_frame)
content_frame.pack(fill="both", expand=True, padx=10, pady=10)

profile_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=20, weight="bold"))
profile_label.pack(pady=(10, 5))

temp_label = ctk.CTkLabel(content_frame, text="当前为临时配置", 
                         font=ctk.CTkFont(size=14), 
                         text_color=TEMP_COLOR)

# 备注显示标签
note_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=12), text_color="#888888")
note_label.pack(pady=2)

info_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=14))
info_label.pack(pady=10)

# 按钮框架
action_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
action_frame.pack(pady=10, fill="x")

load_button = ctk.CTkButton(
    action_frame, 
    text="加载配置", 
    command=load_profile,
    fg_color=PRIMARY_COLOR,
    hover_color=ACCENT_COLOR,
    font=ctk.CTkFont(size=14, weight="bold"),
    width=120,
    height=40
)
load_button.pack(side="left", padx=5)

delete_button = ctk.CTkButton(
    action_frame, 
    text="删除配置", 
    command=delete_profile,
    fg_color=DANGER_COLOR,
    hover_color="#c1121f",
    font=ctk.CTkFont(size=14),
    width=120,
    height=40
)
delete_button.pack(side="left", padx=5)

rename_button = ctk.CTkButton(
    action_frame, 
    text="重命名", 
    command=rename_profile_ui,
    fg_color="#b6a12b",
    hover_color="#c1121f",
    font=ctk.CTkFont(size=14),
    width=100,
    height=40
)
rename_button.pack(side="left", padx=5)

# 编辑备注按钮
edit_note_button = ctk.CTkButton(
    action_frame, 
    text="编辑备注", 
    command=lambda: edit_profile_note_ui(),
    fg_color=SUCCESS_COLOR,
    hover_color="#1d7d74",
    font=ctk.CTkFont(size=14),
    width=100,
    height=40
)
edit_note_button.pack(side="left", padx=5)

# 临时配置和桌面图标控制框架
temp_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
temp_frame.pack(pady=10, fill="x")

temp_button = ctk.CTkButton(
    temp_frame, 
    text="打开临时桌面", 
    command=open_temporary_desktop,
    fg_color=TEMP_COLOR,
    hover_color="#e76f51",
    font=ctk.CTkFont(size=14),
    width=150,
    height=40
)
temp_button.pack(side="left", padx=5)

default_button = ctk.CTkButton(
    temp_frame, 
    text="恢复默认桌面", 
    command=reset_desktop_to_default,
    fg_color=SUCCESS_COLOR,
    hover_color="#1d7d74",
    font=ctk.CTkFont(size=14),
    width=150,
    height=40
)
default_button.pack(side="left", padx=5)

# 桌面图标控制按钮
hide_icons_button = ctk.CTkButton(
    temp_frame, 
    text="隐藏桌面图标", 
    command=lambda: toggle_desktop_icons_from_tray(True),
    fg_color="#6c757d",
    hover_color="#5a6268",
    font=ctk.CTkFont(size=14),
    width=120,
    height=40
)
hide_icons_button.pack(side="left", padx=5)

show_icons_button = ctk.CTkButton(
    temp_frame, 
    text="显示桌面图标", 
    command=lambda: toggle_desktop_icons_from_tray(False),
    fg_color="#17a2b8",
    hover_color="#138496",
    font=ctk.CTkFont(size=14),
    width=120,
    height=40
)
show_icons_button.pack(side="left", padx=5)

# 创建配置文件区域
create_frame = ctk.CTkFrame(main_frame)
create_frame.pack(fill="x", padx=10, pady=10)

ctk.CTkLabel(create_frame, text="创建新配置:", font=ctk.CTkFont(size=16)).pack(side="left", padx=10)
profile_entry = ctk.CTkEntry(create_frame, width=200)
profile_entry.pack(side="left", padx=10)

create_button = ctk.CTkButton(
    create_frame, 
    text="创建配置", 
    command=create_profile,
    fg_color=SUCCESS_COLOR,
    hover_color="#1d7d74",
    font=ctk.CTkFont(size=14)
)
create_button.pack(side="left", padx=10)

# 状态栏
status_frame = ctk.CTkFrame(root, fg_color="transparent")
status_frame.pack(fill="x", padx=10, pady=5)

status_label = ctk.CTkLabel(status_frame, text="", font=ctk.CTkFont(size=12))
status_label.pack(side="left", padx=10)

version_label = ctk.CTkLabel(status_frame, text="v1.0", font=ctk.CTkFont(size=12))
version_label.pack(side="right", padx=10)

# 启动时检查是否有临时配置
active_profile = check_temp_profile()
profile_var.set(active_profile)

# 右键菜单设置框架
context_menu_frame = ctk.CTkFrame(main_frame)
context_menu_frame.pack(fill="x", padx=10, pady=10)
register_button = ctk.CTkButton(
    context_menu_frame, 
    text="添加右键快捷方式", 
    command=register_context_menu,
    fg_color=PRIMARY_COLOR,
    hover_color=ACCENT_COLOR,
    font=ctk.CTkFont(size=14)
)
register_button.pack(side="left", padx=10)

unregister_button = ctk.CTkButton(
    context_menu_frame, 
    text="移除右键快捷方式", 
    command=unregister_context_menu,
    fg_color=DANGER_COLOR,
    hover_color="#c1121f",
    font=ctk.CTkFont(size=14)
)
unregister_button.pack(side="left", padx=10)

# set start profile
update_profiles()

# setup the tray
tray_icon = setup_tray_icon()
def run_tray():
    tray_icon.run()

# start the tray thread
tray_thread = threading.Thread(target=run_tray, daemon=True)
tray_thread.start()

if __name__ == "__main__":
    try:
        root.withdraw()
        root.mainloop()
    except KeyboardInterrupt:
        if tray_icon:
            tray_icon.stop()
    finally:
        if tray_icon:
            tray_icon.stop()
        sys.exit(0)