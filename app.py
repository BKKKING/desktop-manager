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

# 颜色
PRIMARY_COLOR = "#1f538d"
ACCENT_COLOR = "#3a7ebf"
DANGER_COLOR = "#e63946"
SUCCESS_COLOR = "#2a9d8f"
TEMP_COLOR = "#f4a261"

# ===================== 新增功能: 桌面图标隐藏/显示 =====================
def get_desktop_icons_state():
    """获取当前桌面图标显示状态
    返回: True 表示显示, False 表示隐藏
    """
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, "HideIcons")
            return value == 0  # 0 表示显示, 1 表示隐藏
    except FileNotFoundError:
        # 如果键不存在,默认显示图标
        return True
    except Exception as e:
        print(f"读取桌面图标状态时出错: {e}")
        return True

def set_desktop_icons_state(show_icons):
    """设置桌面图标显示或隐藏
    参数: show_icons=True 显示, show_icons=False 隐藏
    """
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            # HideIcons = 0 显示, 1 隐藏
            winreg.SetValueEx(key, "HideIcons", 0, winreg.REG_DWORD, 0 if show_icons else 1)
        
        # 刷新桌面使更改生效(无需重启资源管理器)
        import ctypes
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x111, 0x7402, 0)
        
        return True
    except Exception as e:
        print(f"设置桌面图标状态时出错: {e}")
        return False

def hide_desktop_icons():
    """隐藏桌面图标"""
    if not get_desktop_icons_state():
        create_toast_notification("桌面图标已经是隐藏状态", duration=2)
        return
    
    if set_desktop_icons_state(False):
        create_toast_notification("桌面图标已隐藏", duration=3)
    else:
        create_toast_notification("隐藏桌面图标失败", duration=3)

def show_desktop_icons():
    """显示桌面图标"""
    if get_desktop_icons_state():
        create_toast_notification("桌面图标已经是显示状态", duration=2)
        return
    
    if set_desktop_icons_state(True):
        create_toast_notification("桌面图标已显示", duration=3)
    else:
        create_toast_notification("显示桌面图标失败", duration=3)

# ===================== 新增功能: 配置备注编辑 =====================
def get_profile_note_path(profile_name):
    """获取配置备注文件的路径"""
    return f"{basePath}/{profile_name}_note.txt"

def get_profile_note(profile_name):
    """获取配置的备注内容"""
    note_path = get_profile_note_path(profile_name)
    if os.path.exists(note_path):
        with open(note_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""

def save_profile_note(profile_name, note_content):
    """保存配置的备注内容
    返回: (是否成功, 消息)
    """
    if len(note_content) > 100:
        return False, "备注内容不能超过100个字符"
    
    try:
        note_path = get_profile_note_path(profile_name)
        with open(note_path, "w", encoding="utf-8") as f:
            f.write(note_content)
        return True, "备注保存成功"
    except Exception as e:
        return False, f"保存备注失败: {str(e)}"

def open_note_editor(profile_name=""):
    """打开备注编辑窗口
    如果没有指定 profile_name,则使用当前激活的配置
    """
    if not profile_name:
        profile_name = get_active_profile()
    
    current_note = get_profile_note(profile_name)
    
    # 创建备注编辑窗口
    note_window = ctk.CTkToplevel()
    note_window.title(f"编辑备注 - {profile_name}")
    note_window.geometry("400x200")
    note_window.resizable(False, False)
    note_window.attributes("-topmost", True)
    
    # 居中显示
    screen_width = note_window.winfo_screenwidth()
    screen_height = note_window.winfo_screenheight()
    x = (screen_width - 400) // 2
    y = (screen_height - 200) // 2
    note_window.geometry(f"400x200+{x}+{y}")
    
    # 标签
    label = ctk.CTkLabel(
        note_window, 
        text=f"为配置 '{profile_name}' 添加备注:",
        font=ctk.CTkFont(size=14)
    )
    label.pack(pady=(15, 5))
    
    # 提示文字
    hint_label = ctk.CTkLabel(
        note_window, 
        text="(最多100个字符)",
        font=ctk.CTkFont(size=10),
        text_color="gray"
    )
    hint_label.pack()
    
    # 输入框
    text_var = ctk.StringVar(value=current_note)
    text_entry = ctk.CTkEntry(
        note_window, 
        width=350,
        textvariable=text_var
    )
    text_entry.pack(pady=10, padx=20)
    text_entry.focus_set()
    
    # 字符计数标签
    count_label = ctk.CTkLabel(
        note_window, 
        text=f"{len(current_note)}/100",
        font=ctk.CTkFont(size=10),
        text_color="gray"
    )
    count_label.pack()
    
    def update_count(*args):
        current_length = len(text_var.get())
        count_label.configure(text=f"{current_length}/100")
        if current_length > 100:
            count_label.configure(text_color=DANGER_COLOR)
        else:
            count_label.configure(text_color="gray")
    
    text_var.trace_add("write", update_count)
    
    # 按钮框架
    button_frame = ctk.CTkFrame(note_window, fg_color="transparent")
    button_frame.pack(pady=10)
    
    def save_and_close():
        note_content = text_var.get().strip()
        success, message = save_profile_note(profile_name, note_content)
        if success:
            create_toast_notification(message, duration=2)
            note_window.destroy()
        else:
            messagebox.showwarning("提示", message)
    
    save_button = ctk.CTkButton(
        button_frame,
        text="保存",
        command=save_and_close,
        fg_color=SUCCESS_COLOR,
        hover_color="#1d7d74",
        width=80
    )
    save_button.pack(side="left", padx=5)
    
    cancel_button = ctk.CTkButton(
        button_frame,
        text="取消",
        command=note_window.destroy,
        fg_color="gray",
        hover_color="#555555",
        width=80
    )
    cancel_button.pack(side="left", padx=5)
    
    # 绑定回车保存
    note_window.bind("<Return>", lambda e: save_and_close())
    note_window.bind("<Escape>", lambda e: note_window.destroy())
    
    note_window.grab_set()
    note_window.wait_window()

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
        print(f"Error saving theme: {e}")

    ######################## 
    # get the icons layout file from the registry
    if profile == "":
        profile = profile_var.get()
    file_path = f'{basePath}/{profile}.reg'
    print("Saving the registry...")
    command = f'reg export "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\Shell\\Bags\\1\\Desktop" "{file_path}" /y'
    os.system(command)
    create_toast_notification(f"Layout saved for {profile}")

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
    """ restore the layout of the seleted profile """
    profile = profile_var.get()
    file_path = f'{basePath}/{profile}.reg'
    desktop_path_file = f"{basePath}/{profile}_desktop.txt"
    print(desktop_path_file)
    
    if os.path.exists(file_path):
        print("Registry import...")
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
        messagebox.showwarning("保留名称", "'temp' 是临时配置的保留名称。请选择其他名称。")
        return
        
    if nuovo_profilo in get_profiles(): # check if the name is already used
        result = messagebox.askyesno("配置已存在", f"配置 '{nuovo_profilo}' 已存在。是否覆盖?")
        if not result:
            return
    
    desktop_path = filedialog.askdirectory(title="为此配置选择桌面文件夹") or defaultDesktop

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
    create_toast_notification(f"Profile '{nuovo_profilo}' created succesfly!")
    profile_entry.delete(0, 'end') 
    updateTrayIcon()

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

    ctk.CTkLabel(create_profile_w, text="创建配置", font=ctk.CTkFont(size=14), text_color="white").pack(expand=True)
    profileName = tk.Entry(create_profile_w, bg="#6aa2d3", border=0)
    profileName.pack(expand=True)
    ctk.CTkButton(
        create_profile_w,
        text="创建配置",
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
        messagebox.showwarning("保留名称", "'temp' 是临时配置的保留名称。请选择其他名称。")
        return
        
    if new_profile in get_profiles():
        result = messagebox.askyesno("配置已存在", f"配置 '{new_profile}' 已存在。是否覆盖?")
        if not result:
            return
    
    desktop_path = filedialog.askdirectory(title="为此配置选择桌面文件夹") or defaultDesktop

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
    create_toast_notification(f"Profile '{new_profile}' successfully created!")
    updateTrayIcon()

def updateTrayIcon():
    try:
        if 'tray_icon' in globals():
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
    
    status_label.configure(text=f"配置 '{profile}' 加载成功!")
    root.after(3000, lambda: status_label.configure(text=""))
    updateTrayIcon()

def delete_profile():

    profile_to_delete = profile_var.get()
    if profile_to_delete == "default":
        messagebox.showwarning("错误", "无法删除默认配置!")
        return
        
    if profile_to_delete == "temp":
        messagebox.showwarning("错误", "无法删除临时配置! 加载其他配置时会自动删除临时配置。")
        return
    
    if profile_to_delete == get_active_profile():
        result = messagebox.askyesno("注意", "您即将删除当前激活的配置。继续?")
        if not result:
            return
    
    result = messagebox.askyesno("确认", f"确定要删除配置 '{profile_to_delete}' 吗?")
    if not result:
        return

    try:
        os.remove(f"{basePath}/{profile_to_delete}.reg")
        os.remove(f"{basePath}/{profile_to_delete}_desktop.txt")
        if os.path.exists(f"{basePath}/{profile_to_delete}.theme"):
            os.remove(f"{basePath}/{profile_to_delete}.theme")
    except FileNotFoundError as e:
        print(f"File not found during deletion: {e}")
    
    # Se il profilo eliminato era quello attivo, passa a default
    if profile_to_delete == get_active_profile():
        set_active_profile("default")
    
    update_profiles()
    create_toast_notification(f"Profile '{profile_to_delete}' deleted!")
    updateTrayIcon()

def rename_profile(profile, newName, ui):
    ui.destroy()
    try:
        os.rename(f"{basePath}/{profile}.reg", f"{basePath}/{newName.replace(' ', '_')}.reg")
        os.rename(f"{basePath}/{profile}_desktop.txt", f"{basePath}/{newName.replace(' ', '_')}_desktop.txt")
        os.rename(f"{basePath}/{profile}.theme", f"{basePath}/{newName.replace(' ', '_')}.theme")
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
        print(f"Profile '{profile}' not found.")

    # Save the JSON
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

    ctk.CTkLabel(create_profile_w, text=f"重命名配置: {profile}", font=ctk.CTkFont(size=14), text_color="white").pack(expand=True)
    profileName = tk.Entry(create_profile_w, bg="#6aa2d3", border=0)
    profileName.pack(expand=True)
    ctk.CTkButton(
        create_profile_w,
        text="重命名配置",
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
        messagebox.showwarning("错误", "无法删除默认配置!")
        return
        
    if profile_to_delete == "temp":
        messagebox.showwarning("错误", "无法删除临时配置!")
        return
    
    if profile_to_delete == get_active_profile():
        result = messagebox.askyesno("注意", "您即将删除当前激活的配置。继续?")
        if not result:
            return
    
    result = messagebox.askyesno("确认", f"确定要删除配置 '{profile_to_delete}' 吗?")
    if not result:
        return

    try:
        os.remove(f"{basePath}/{profile_to_delete}.reg")
        os.remove(f"{basePath}/{profile_to_delete}_desktop.txt")
        if os.path.exists(f"{basePath}/{profile_to_delete}.theme"):
            os.remove(f"{basePath}/{profile_to_delete}.theme")
    except FileNotFoundError as e:
        print(f"File not found during deletion: {e}")
    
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
    global note_label, info_label, temp_label
    profile_var.set(profile)
    
    # update the label with the selected profile
    profile_label.configure(text=f"配置: {profile}")
    
    # 显示备注内容
    note = get_profile_note(profile)
    if note:
        note_label.configure(text=f"备注: {note}")
        note_label.pack(before=info_label, pady=(0, 5))
    else:
        note_label.pack_forget()
    
    # load the profile information
    try:
        desktop_path = defaultDesktop
        if profile != "default":
            desktop_path_file = f"{basePath}/{profile}_desktop.txt"
            if os.path.exists(desktop_path_file):
                with open(desktop_path_file, "r") as f:
                    desktop_path = f.readline().strip()
        
        info_label.configure(text=f"桌面文件夹: {desktop_path}")
        
        # disable the delete button for default and temp profiles
        if profile in ["default", "temp"]:
            delete_button.configure(state="disabled")
        else:
            delete_button.configure(state="normal")
        
        if profile == "temp":
            temp_label.configure(text="临时配置已激活")
            temp_label.pack(before=note_label if note else info_label, pady=5)
        else:
            temp_label.pack_forget()
            
    except Exception as e:
        print(f"加载配置信息时出错: {e}")
        info_label.configure(text="无法加载配置信息")
    updateTrayIcon()

def open_temporary_desktop(folder_path=None):
    # save the current layout
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    
    if folder_path is None:
        desktop_path = filedialog.askdirectory(title="Select the folder to use as the temporary Desktop")
        if not desktop_path:
            return  # the user canceled the dialog
    else:
        desktop_path = folder_path
    
    # save the temporary desktop path
    with open(f"{basePath}/temp_desktop.txt", "w") as f:
        f.write(desktop_path)  # save the new desktop path
    
    set_active_profile("temp")
    
    # Update the registry
    if update_desktop_registry(desktop_path):
        restart_explorer()
        create_toast_notification(f"Temporary desktop activated: {os.path.basename(desktop_path)}")
        
        # update the interface 
        if 'root' in globals():
            update_profiles()
            change_profile("temp")
    else:
        if 'messagebox' in globals():
            messagebox.showerror("Error", "Unable to update system registry")
        else:
            print("Error: Unable to update system registry")

def reset_desktop_to_default():
    # save the current layout
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    
    set_active_profile("default")
    
    # Update the registry
    if update_desktop_registry(defaultDesktop):
        restart_explorer()
        create_toast_notification("Default desktop restored")
        
        # update the interface
        update_profiles()
        change_profile("default")
    else:
        messagebox.showerror("Error", "Unable to update system registry")

def check_temp_profile(): # check if a temporary profile is active at startup
    if os.path.exists(tempMarkerFile):
        result = messagebox.askyesno(
            "检测到临时配置", 
            "检测到上次会话激活的临时配置。\n"
            "是否恢复默认配置?"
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

    menu_items = []

    menu_items.append(pystray.MenuItem(f"当前配置: {active_profile}", None, enabled=False))
    menu_items.append(pystray.MenuItem("打开管理器", show_window))
    menu_items.append(pystray.Menu.SEPARATOR)
    # 桌面图标隐藏/显示选项
    menu_items.append(pystray.MenuItem("隐藏桌面图标", hide_desktop_icons))
    menu_items.append(pystray.MenuItem("显示桌面图标", show_desktop_icons))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(pystray.MenuItem("创建配置", create_profile_ui))
    # "change profile"  button with the list of profiles
    profile_items = []
    for profile in profiles:
        # function to switch profile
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
                        create_toast_notification(f"Profile '{p}' loaded")
                        
                        # reload the tray icon menu for show the changes
                        tray_icon.menu = create_tray_menu()
                                        
                    themePath = fr"{basePath}/{p}.theme"
                    if not os.path.exists(themePath):
                        themePath = get_current_theme_path()
                    if themePath and os.path.exists(themePath):
                        apply_theme(themePath)

                    
            return switch_profile
        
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
        
        def editNoteForProfile(profile):
            def editNote():
                open_note_editor(profile)
            return editNote
        
        optionProfile = [pystray.MenuItem("加载", create_profile_switcher(profile)), 
                         pystray.MenuItem("删除", eliminaProfile(profile)), 
                         pystray.MenuItem("重命名", rinominaProfile(profile)), 
                         pystray.MenuItem("打开配置文件夹",goToDir(profile)),
                         pystray.MenuItem("编辑备注", editNoteForProfile(profile))]

        profile_items.append(pystray.MenuItem(
            profile, 
            pystray.Menu(*optionProfile),#create_profile_switcher(profile),
            checked=lambda item, p=profile: get_active_profile() == p,
            radio=True
        ))
    
    menu_items.append(pystray.MenuItem("配置列表", pystray.Menu(*profile_items)))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(pystray.MenuItem("临时桌面", lambda: (show_window(), open_temporary_desktop())))
    #menu_items.append(pystray.MenuItem("恢复默认桌面", lambda: (reset_desktop_to_default(), tray_icon.menu = create_tray_menu()))) 
    menu_items.append(pystray.Menu.SEPARATOR)
    # 编辑当前配置备注
    menu_items.append(pystray.MenuItem("编辑当前配置备注", open_note_editor))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(pystray.MenuItem("退出", exit_app))
    
    return pystray.Menu(*menu_items)

def setup_tray_icon():
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        icon_image = Image.open('icon.ico')
        # Resize the icon to a standard size
        icon_image = icon_image.resize((32, 32), Image.Resampling.LANCZOS)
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
    create_toast_notification("桌面配置管理器仍在后台运行", duration=5)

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
    # with this if you click with the right click 
    # of the mouse on a folder will appear the option 
    # to create a profile (/ temp profile) from that folder 
    try:
        # get the executable path
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
            exe_path = os.path.abspath(exe_path)
            print(f"Executable found: {exe_path}")
            
        else: # if it isn't compiled we need the script path
            # Python Script
            exe_path = sys.argv[0]
            exe_path = f'"{sys.executable}" "{os.path.abspath(exe_path)}"'
            print(f"Script found: {exe_path}")

        # option for open a folder as a temp profile
        temp_key = winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop")
        winreg.SetValueEx(temp_key, "", 0, winreg.REG_SZ, "Open as Temporary Desktop")
        winreg.SetValueEx(temp_key, "Icon", 0, winreg.REG_SZ, exe_path)
        temp_cmd_key = winreg.CreateKey(temp_key, "command")
        winreg.SetValueEx(temp_cmd_key, "", 0, winreg.REG_SZ, f'{exe_path} --temp "%1"')
        
        # option for create a new profile 
        new_key = winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile")
        winreg.SetValueEx(new_key, "", 0, winreg.REG_SZ, "Create desktop profile")
        winreg.SetValueEx(new_key, "Icon", 0, winreg.REG_SZ, exe_path)
        new_cmd_key = winreg.CreateKey(new_key, "command")
        winreg.SetValueEx(new_cmd_key, "", 0, winreg.REG_SZ, f'{exe_path} --new "%1"')
        
        print("Options successfully registered.")
        return True
    except Exception as e:
        print(f"Error registering context menu: {e}")
        return False

def unregister_context_menu(): # remove the right click options
    try:
        # remove the keys from the registry
        try:
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop\command")
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_TempDesktop")
        except Exception as e:
            print(f"Advice: {e}")
            
        try:
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile\command")
            winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, r"Directory\shell\DPM_NewProfile")
        except Exception as e:
            print(f"Advice: {e}")
        
        print("Options removed successfully.")
        return True
    except Exception as e:
        print(f"Error removing context menu: {e}")
        return False

def create_new_profile_from_folder(folder_path):
    """Crea un nuovo profilo utilizzando la cartella specificata come desktop."""
    # get the folder name and set it as profile name
    folder_name = os.path.basename(folder_path)
    profile_name = f"{folder_name}_profile"
    
    # create the profile
    with open(f"{basePath}/{profile_name}.reg", "w") as f:
        f.write("")
    
    with open(f"{basePath}/{profile_name}_desktop.txt", "w") as f:
        f.write(folder_path)  # save the desktop path
        
    currentTheme = get_current_theme_path()
    if currentTheme is None:
        currentTheme = r"C:\WINDOWS\resources\Themes\themeD.theme"
    sht.copy(currentTheme, fr"{basePath}/{profile_name}.theme")
    
    # save active layout
    active_profile = get_active_profile()
    if active_profile != "temp":
        save_layout(active_profile)
    else:
        clean_temp_profile()
    
    # set the new profile
    set_active_profile(profile_name)
    
    # update the registry
    if update_desktop_registry(folder_path):
        restart_explorer()
        create_toast_notification(f"New profile '{profile_name}' created and activated!")
    else:
        print("Error: Unable to update registry")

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
                print("Context menu successfully registered.")
            else:
                print("Error registering context menu.")
            sys.exit(0)
            
        elif sys.argv[1] == "--unregister":
            if unregister_context_menu():
                print("Context menu removed successfully.")
            else:
                print("Error removing context menu.")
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

# 主界面布局
main_frame = ctk.CTkFrame(root)
main_frame.pack(fill="both", expand=True, padx=10, pady=10)

# 顶部标题栏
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

# 可用配置
profiles_label = ctk.CTkLabel(main_frame, text="可用配置:", font=ctk.CTkFont(size=16))
profiles_label.pack(anchor="w", padx=10, pady=(5, 0))

profiles_container = ctk.CTkFrame(main_frame)
profiles_container.pack(fill="x", padx=10, pady=5)

profiles_frame = ctk.CTkFrame(profiles_container, fg_color=("#e0e0e0", "#333333"))
profiles_frame.pack(fill="x", padx=5, pady=5)

# 配置信息显示区域
content_frame = ctk.CTkFrame(main_frame)
content_frame.pack(fill="both", expand=True, padx=10, pady=10)

profile_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=20, weight="bold"))
profile_label.pack(pady=(10, 5))

temp_label = ctk.CTkLabel(content_frame, text="临时配置已激活", 
                         font=ctk.CTkFont(size=14), 
                         text_color=TEMP_COLOR)

# 新增: 备注显示标签
note_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=12), 
                          text_color="gray", wraplength=500)
note_label.pack(pady=(0, 5))

info_label = ctk.CTkLabel(content_frame, text="", font=ctk.CTkFont(size=14))
info_label.pack(pady=10)

# Frame for the buttons
action_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
action_frame.pack(pady=10, fill="x")

load_button = ctk.CTkButton(
    action_frame, 
    text="加载配置", 
    command=load_profile,
    fg_color=PRIMARY_COLOR,
    hover_color=ACCENT_COLOR,
    font=ctk.CTkFont(size=14, weight="bold"),
    width=150,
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
    width=150,
    height=40
)
delete_button.pack(side="left", padx=5)
rinomina_button = ctk.CTkButton(
    action_frame, 
    text="重命名配置", 
    command=rename_profile_ui,
    fg_color="#b6a12b",
    hover_color="#c1121f",
    font=ctk.CTkFont(size=14),
    width=150,
    height=40
)
rinomina_button.pack(side="left", padx=5)

# 新增: 编辑备注按钮
note_button = ctk.CTkButton(
    action_frame, 
    text="编辑备注", 
    command=open_note_editor,
    fg_color="#6c5ce7",
    hover_color="#5b4cd3",
    font=ctk.CTkFont(size=14),
    width=150,
    height=40
)
note_button.pack(side="left", padx=5)

# temp
temp_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
temp_frame.pack(pady=10, fill="x")

temp_button = ctk.CTkButton(
    temp_frame, 
    text="打开临时桌面", 
    command=open_temporary_desktop,
    fg_color=TEMP_COLOR,
    hover_color="#e76f51",
    font=ctk.CTkFont(size=14),
    width=200,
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
    width=200,
    height=40
)
default_button.pack(side="left", padx=5)

# 创建配置区域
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

# Status
status_frame = ctk.CTkFrame(root, fg_color="transparent")
status_frame.pack(fill="x", padx=10, pady=5)

status_label = ctk.CTkLabel(status_frame, text="", font=ctk.CTkFont(size=12))
status_label.pack(side="left", padx=10)

version_label = ctk.CTkLabel(status_frame, text="v1.0", font=ctk.CTkFont(size=12))
version_label.pack(side="right", padx=10)

# Check if there is a temp profile at the start
active_profile = check_temp_profile()
profile_var.set(active_profile)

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
    text="移除快捷方式", 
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