import os
import re
import json
import time
import shutil
import winreg
import subprocess
import webbrowser
import threading
import customtkinter as ctk
from tkinter import messagebox

def get_roblox_version_folders():
    versions_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions")
    if not os.path.exists(versions_dir):
        return []
    folders = []
    for folder in os.listdir(versions_dir):
        full_path = os.path.join(versions_dir, folder)
        if os.path.isfile(os.path.join(full_path, "RobloxPlayerBeta.exe")):
            folders.append(full_path)
    return folders

def is_roblox_running():
    try:
        out = subprocess.check_output('tasklist /FI "IMAGENAME eq RobloxPlayerBeta.exe"', shell=True).decode("cp866", errors="ignore")
        return "RobloxPlayerBeta.exe" in out
    except Exception:
        return False

def optimize_windows_for_roblox(folders, enable=True):
    try:
        guid = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c" if enable else "381b4222-f694-41f0-9685-ff5bb260df2e"
        subprocess.Popen(f"powercfg /setactive {guid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

    for folder in folders:
        exe_path = os.path.join(folder, "RobloxPlayerBeta.exe")
        try:
            k1 = winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers")
            if enable:
                winreg.SetValueEx(k1, exe_path, 0, winreg.REG_SZ, "~ DISABLEDXMAXIMIZEDWINDOWEDMODE HIGHDPIAWARE")
            else:
                try:
                    winreg.DeleteValue(k1, exe_path)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(k1)

            k2 = winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences")
            if enable:
                winreg.SetValueEx(k2, exe_path, 0, winreg.REG_SZ, "GpuPreference=2;")
            else:
                try:
                    winreg.DeleteValue(k2, exe_path)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(k2)
        except Exception:
            pass

    if enable:
        try:
            subprocess.Popen('wmic process where name="RobloxPlayerBeta.exe" CALL setpriority 128', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

def clean_roblox_cache():
    cache_dirs = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "http"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "logs"),
        os.path.join(os.environ.get("TEMP", ""), "Roblox")
    ]
    for d in cache_dirs:
        if os.path.exists(d):
            try:
                shutil.rmtree(d)
                os.makedirs(d, exist_ok=True)
            except Exception:
                pass

def toggle_roblox_textures(remove=True):
    folders = get_roblox_version_folders()
    if not folders:
        return False, "Папка Roblox не найдена!"
    for folder in folders:
        tex_dir = os.path.join(folder, "PlatformContent", "pc", "textures")
        bak_dir = os.path.join(folder, "PlatformContent", "pc", "textures_backup")
        if remove and os.path.exists(tex_dir) and not os.path.exists(bak_dir):
            try:
                os.rename(tex_dir, bak_dir)
            except Exception:
                pass
        elif not remove and os.path.exists(bak_dir) and not os.path.exists(tex_dir):
            try:
                os.rename(bak_dir, tex_dir)
            except Exception:
                pass
    return True, "Готово"

def update_global_settings(fps_limit, reset=False):
    xml_path = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "GlobalBasicSettings_13.xml")
    if os.path.isfile(xml_path):
        try:
            with open(xml_path, "r", encoding="utf-8") as f:
                content = f.read()
            content = re.sub(r'(<int name="FramerateCap">)\d+(</int>)', rf'\g<1>{fps_limit}\g<2>', content)
            if not reset:
                content = re.sub(r'(<int name="GraphicsQualityLevel">)\d+(</int>)', r'\g<1>1\g<2>', content)
                content = re.sub(r'(<token name="SavedQualityLevel">)\d+(</token>)', r'\g<1>1\g<2>', content)
            with open(xml_path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception:
            pass
def reset_all_roblox_tweaks():
    folders = get_roblox_version_folders()
    if not folders:
        return False, "Папка Roblox не найдена!"
    for folder in folders:
        cs_dir = os.path.join(folder, "ClientSettings")
        if os.path.exists(cs_dir):
            try:
                shutil.rmtree(cs_dir)
            except Exception:
                pass
    toggle_roblox_textures(remove=False)
    update_global_settings("60", reset=True)
    optimize_windows_for_roblox(folders, enable=False)
    return True, "Все настройки Roblox и Windows полностью возвращены к стандарту!"

def apply_full_optimization(fps_limit, gray_sky, remove_textures, win_boost, render_api):
    target_folders = get_roblox_version_folders()
    if not target_folders:
        return False, "Не найден RobloxPlayerBeta.exe!"

    toggle_roblox_textures(remove=remove_textures)
    update_global_settings(fps_limit, reset=False)
    clean_roblox_cache()
    optimize_windows_for_roblox(target_folders, enable=win_boost)

    flags = {
        "DFIntTaskSchedulerTargetFps": int(fps_limit) if fps_limit.isdigit() else 240,
        "FIntRenderShadowIntensity": 0,
        "FIntDebugForceMSAASamples": 0,
        "DFFlagDebugPauseVoxelizer": True,
        "FFlagDebugForceFutureIsBrightPhase3": False,
        "DFIntDebugFRMQualityLevelOverride": 1,
        "DFFlagTextureQualityOverrideEnabled": True,
        "DFIntTextureQualityOverride": 0,
        "FIntFRMMaxGrassDistance": 0,
        "FIntFRMMinGrassDistance": 0,
        "FIntGrassMovementReducedMotionFactor": 0,
        "DFIntCSGLevelOfDetailSwitchingDistance": 0,
        "DFIntCSGLevelOfDetailSwitchingDistanceL12": 0,
        "DFIntCSGLevelOfDetailSwitchingDistanceL23": 0,
        "DFIntCSGLevelOfDetailSwitchingDistanceL34": 0,
        "FIntTerrainArraySliceSize": 0
    }

    if gray_sky:
        flags["FFlagDebugSkyGray"] = True

    if render_api == "Direct3D10":
        flags["FFlagDebugGraphicsPreferD3D11FL10"] = True
    elif render_api == "Direct3D11":
        flags["FFlagDebugGraphicsPreferD3D11"] = True
    elif render_api == "Vulkan":
        flags["FFlagDebugGraphicsPreferVulkan"] = True

    for folder in target_folders:
        client_settings_dir = os.path.join(folder, "ClientSettings")
        os.makedirs(client_settings_dir, exist_ok=True)
        json_path = os.path.join(client_settings_dir, "ClientAppSettings.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(flags, f, indent=4)

    return True, "Полная оптимизация Windows + Roblox применена!"

def restart_roblox_process(place_id):
    os.system("taskkill /f /im RobloxPlayerBeta.exe")
    time.sleep(1.5)
    place_id = place_id.strip()
    if place_id.isdigit():
        webbrowser.open(f"roblox://placeId={place_id}")
    else:
        webbrowser.open("roblox://")
    time.sleep(4)
    optimize_windows_for_roblox(get_roblox_version_folders(), enable=True)

def build_visual_page(parent):
    page = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(page, text="FULL SYSTEM & ROBLOX OPTIMIZER", font=("Segoe UI", 13, "bold"), text_color="#ff2a85").pack(anchor="w", padx=24, pady=(10, 4))

    box = ctk.CTkFrame(page, fg_color="#120933", corner_radius=14, border_width=1, border_color="#2a176e")
    box.pack(fill="x", padx=24)

    row_fps = ctk.CTkFrame(box, fg_color="transparent")
    row_fps.pack(fill="x", padx=18, pady=(8, 4))
    ctk.CTkLabel(row_fps, text="Лимит FPS (Unlocker):", font=("Segoe UI", 12, "bold")).pack(side="left")
    fps_menu = ctk.CTkOptionMenu(row_fps, values=["120", "144", "240", "999"], width=110, fg_color="#7918f2", button_color="#ff2a85")
    fps_menu.set("240")
    fps_menu.pack(side="right")

    row_api = ctk.CTkFrame(box, fg_color="transparent")
    row_api.pack(fill="x", padx=18, pady=4)
    ctk.CTkLabel(row_api, text="Графический движок:", font=("Segoe UI", 12, "bold")).pack(side="left")
    api_menu = ctk.CTkOptionMenu(row_api, values=["Direct3D10", "Direct3D11", "Vulkan"], width=130, fg_color="#7918f2", button_color="#ff2a85")
    api_menu.set("Direct3D10")
    api_menu.pack(side="right")

    sky_sw = ctk.CTkSwitch(box, text="Серое небо (Отключить скайбокс)", progress_color="#a855f7", font=("Segoe UI", 12))
    sky_sw.select()
    sky_sw.pack(anchor="w", padx=18, pady=3)

    tex_sw = ctk.CTkSwitch(box, text="Удалить текстуры мира (Режим пластика)", progress_color="#06b6d4", font=("Segoe UI", 12))
    tex_sw.select()
    tex_sw.pack(anchor="w", padx=18, pady=3)

    win_sw = ctk.CTkSwitch(box, text="Оптимизация Windows (GPU, питание, кэш)", progress_color="#10b981", font=("Segoe UI", 12))
    win_sw.select()
    win_sw.pack(anchor="w", padx=18, pady=(3, 10))

    action_row = ctk.CTkFrame(page, fg_color="transparent")
    action_row.pack(fill="x", padx=24, pady=(10, 0))

    def on_save():
        ok, msg = apply_full_optimization(fps_menu.get(), bool(sky_sw.get()), bool(tex_sw.get()), bool(win_sw.get()), api_menu.get())
        if not ok:
            messagebox.showerror("Ошибка", msg)
            return
        if is_roblox_running():
            launcher = getattr(parent, "master", None)
            pid = launcher.place_entry.get().strip() if launcher and hasattr(launcher, "place_entry") else ""
            threading.Thread(target=restart_roblox_process, args=(pid,), daemon=True).start()
            messagebox.showinfo("Оптимизация", f"{msg}\nПерезапускаю Roblox!")
        else:
            messagebox.showinfo("Оптимизация", msg)

    def on_reset():
        ok, msg = reset_all_roblox_tweaks()
        if not ok:
            messagebox.showerror("Ошибка", msg)
            return
        if is_roblox_running():
            launcher = getattr(parent, "master", None)
            pid = launcher.place_entry.get().strip() if launcher and hasattr(launcher, "place_entry") else ""
            threading.Thread(target=restart_roblox_process, args=(pid,), daemon=True).start()
            messagebox.showinfo("Сброс", f"{msg}\nПерезапускаю стандартный Roblox!")
        else:
            messagebox.showinfo("Сброс", msg)

    ctk.CTkButton(action_row, text="ПОЛНАЯ ОПТИМИЗАЦИЯ", height=40, corner_radius=10, font=("Segoe UI", 12, "bold"), fg_color="#ff2a85", hover_color="#d91bb5", command=on_save).pack(side="left", expand=True, fill="x", padx=(0, 4))
    ctk.CTkButton(action_row, text="СБРОСИТЬ ВСЁ", height=40, corner_radius=10, font=("Segoe UI", 12, "bold"), fg_color="#334155", hover_color="#1e293b", command=on_reset).pack(side="right", expand=True, fill="x", padx=(4, 0))
    return page
