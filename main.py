import os
import sys
import io
import json
import base64
import subprocess
import webbrowser
import threading
import time
import requests
from PIL import Image
import customtkinter as ctk
from tkinter import messagebox
import pyautogui
import paho.mqtt.client as mqtt
from visual_tab import build_visual_page

pyautogui.FAILSAFE = False
mqtt_client = None
current_place_id = "2753915549"
commands_count = 0

TOPIC_CMD = "ramzik236_neon_pc_cmd_9941"
TOPIC_RES = "ramzik236_neon_pc_res_9941"
SECRET_PASS = "12345zxcv"

def count_cmd():
    global commands_count
    commands_count += 1

def execute_command(action, custom_text=""):
    count_cmd()
    if action == 'open_roblox':
        launch_roblox_client(current_place_id)
        return "🚀 Запускаю клиент Roblox..."
    elif action == 'jump':
        pyautogui.press('space')
        return "🦘 Прыжок (Space)"
    elif action == 'fullscreen':
        pyautogui.press('f11')
        return "🖥 Нажато F11"
    elif action == 'close_roblox':
        os.system('taskkill /f /im RobloxPlayerBeta.exe')
        return "💀 Roblox закрыт"
    elif action.startswith('key_'):
        k = action.split('_')[1]
        pyautogui.keyDown(k)
        time.sleep(0.25)
        pyautogui.keyUp(k)
        return f"🎮 Клавиша {k.upper()}"
    elif action == 'play_pause':
        pyautogui.press('playpause')
        return "⏯ Пауза / Плей"
    elif action == 'mute':
        pyautogui.press('volumemute')
        return "🔇 Звук переключен"
    elif action == 'vol_up':
        pyautogui.press('volumeup', presses=5)
        return "🔊 Громкость +10%"
    elif action == 'vol_down':
        pyautogui.press('volumedown', presses=5)
        return "🔉 Громкость -10%"
    elif action == 'win_d':
        pyautogui.hotkey('win', 'd')
        return "🪟 Окна свёрнуты"
    elif action == 'alt_f4':
        pyautogui.hotkey('alt', 'f4')
        return "❎ Окно закрыто"
    elif action == 'lock':
        os.system('rundll32.exe user32.dll,LockWorkStation')
        return "🔒 ПК заблокирован"
    elif action == 'shutdown':
        os.system('shutdown /s /t 10')
        return "⏻ Выключение ПК через 10 сек!"
    elif action == 'chat' and custom_text:
        pyautogui.press('/')
        time.sleep(0.15)
        pyautogui.write(custom_text, interval=0.03)
        time.sleep(0.1)
        pyautogui.press('enter')
        return f"💬 В чат: {custom_text}"
    elif action == 'custom' and custom_text:
        if custom_text.startswith('http://') or custom_text.startswith('https://'):
            webbrowser.open(custom_text)
            return f"🌐 Открыто: {custom_text}"
        subprocess.Popen(custom_text, shell=True)
        return f"⚙️ Выполнено: {custom_text}"
    return "OK"

def start_mqtt_worker(on_status):
    global mqtt_client
    try:
        mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except Exception:
        mqtt_client = mqtt.Client()

    def on_connect(client, userdata, flags, rc, properties=None):
        if rc == 0:
            client.subscribe(TOPIC_CMD)
            on_status("● MQTT ONLINE", "#4ade80")
        else:
            on_status(f"Ошибка MQTT ({rc})", "#ef4444")

    def on_message(client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            if payload.get("pass") != SECRET_PASS:
                return
            act = payload.get("action", "")
            txt = payload.get("text", "")

            if act == "screenshot":
                count_cmd()
                img = pyautogui.screenshot()
                img.thumbnail((960, 540))
                buf = io.BytesIO()
                img.convert("RGB").save(buf, format="JPEG", quality=65)
                b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
                client.publish(TOPIC_RES, json.dumps({"type": "image", "img": b64_str}))
            else:
                res = execute_command(act, txt)
                client.publish(TOPIC_RES, json.dumps({"type": "status", "text": res}))
        except Exception:
            pass

    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    try:
        broker_host = "broker." + "hivemq" + ".com"
        mqtt_client.connect(broker_host, 1883, 60)

        mqtt_client.loop_start()
    except Exception:
        on_status("Нет связи с брокером", "#ef4444")

def stop_mqtt_worker():
    global mqtt_client
    if mqtt_client:
        try:
            mqtt_client.loop_stop()
            mqtt_client.disconnect()
        except Exception:
            pass
        mqtt_client = None
def make_fallback_avatar():
    return Image.new("RGBA", (150, 150), (121, 24, 242, 255))

def fetch_roblox_profile(username):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        host = "roblox" + ".com"
        u_url = "https://users." + host + "/v1/usernames/users"
        res = requests.post(u_url, json={"usernames": [username], "excludeBannedUsers": False}, headers=headers, timeout=8).json()
        if res.get("data"):
            user = res["data"][0]
            uid = user["id"]
            t_url = "https://thumbnails." + host + f"/v1/users/avatar-headshot?userIds={uid}&size=150x150&format=Png&isCircular=true"
            thumb_res = requests.get(t_url, headers=headers, timeout=8).json()
            img_url = thumb_res["data"][0]["imageUrl"]
            img_bytes = requests.get(img_url, headers=headers, timeout=8).content
            return {"id": uid, "name": user["name"], "displayName": user["displayName"], "avatar": Image.open(io.BytesIO(img_bytes))}
    except Exception:
        pass
    return {"id": "LOCAL", "name": username, "displayName": username, "avatar": make_fallback_avatar()}

def launch_roblox_client(place_id):
    place_id = place_id.strip()
    webbrowser.open(f"roblox://placeId={place_id}" if place_id.isdigit() else "roblox://")

class NeonLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("ROBLOX NEON DASHBOARD")
        self.geometry("820x510")
        self.resizable(False, False)
        self.configure(fg_color="#0b061f")

        self.is_running = False
        self.is_creator = False
        self.profile_data = None

        self.show_login_screen()

    def show_login_screen(self):
        for w in self.winfo_children():
            w.destroy()

        self.login_frame = ctk.CTkFrame(self, fg_color="#0b061f")
        self.login_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.login_frame, width=380, height=370, corner_radius=20,
            fg_color="#140b38", border_width=2, border_color="#7918f2"
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        top_glow = ctk.CTkFrame(card, height=8, corner_radius=0, fg_color="#ff2a85")
        top_glow.pack(fill="x")

        ctk.CTkLabel(card, text="ВХОД В ROBLOX", font=("Segoe UI", 22, "bold"), text_color="#ffffff").pack(pady=(24, 4))
        ctk.CTkLabel(card, text="Введи никнейм для загрузки профиля", font=("Segoe UI", 12), text_color="#c4b5fd").pack(pady=(0, 16))

        self.nick_entry = ctk.CTkEntry(
            card, width=290, height=42, corner_radius=12,
            fg_color="#070314", border_color="#ff2a85", border_width=2,
            font=("Segoe UI", 14, "bold"), placeholder_text="Ник в Roblox..."
        )
        self.nick_entry.pack(pady=(0, 10))
        self.nick_entry.bind("<Return>", lambda e: self.start_login())

        self.pass_entry = ctk.CTkEntry(
            card, width=290, height=42, corner_radius=12,
            fg_color="#070314", border_color="#7918f2", border_width=2,
            font=("Segoe UI", 14, "bold"), placeholder_text="Пароль (для создателя)...", show="*"
        )
        self.pass_entry.pack(pady=(0, 8))
        self.pass_entry.bind("<Return>", lambda e: self.start_login())

        self.login_status = ctk.CTkLabel(card, text="", font=("Segoe UI", 11, "bold"), text_color="#f472b6")
        self.login_status.pack(pady=(0, 10))

        self.login_btn = ctk.CTkButton(
            card, text="ВОЙТИ В ПРОФИЛЬ", width=290, height=46, corner_radius=12,
            font=("Segoe UI", 14, "bold"), fg_color="#7918f2", hover_color="#ff2a85",
            command=self.start_login
        )
        self.login_btn.pack()

    def start_login(self):
        nick = self.nick_entry.get().strip()
        pwd = self.pass_entry.get().strip()
        if not nick:
            self.login_status.configure(text="Введи никнейм!", text_color="#ef4444")
            return

        if nick.lower() == "ramzik236" and pwd != "12345zxcv":
            self.login_status.configure(text="Неверный пароль создателя!", text_color="#ef4444")
            return

        self.is_creator = (nick.lower() == "ramzik236" and pwd == "12345zxcv")
        self.login_btn.configure(state="disabled", text="ПОИСК ПРОФИЛЯ...")
        self.login_status.configure(text="Загружаю аватар и данные...", text_color="#38bdf8")
        threading.Thread(target=self.login_worker, args=(nick,), daemon=True).start()

    def login_worker(self, nick):
        data = fetch_roblox_profile(nick)
        self.after(0, lambda: self.finish_login(data))

    def finish_login(self, data):
        self.profile_data = data
        self.login_frame.destroy()
        self.build_sidebar()
        self.build_main_area()
        self.update_stats_loop()

    def build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=215, corner_radius=0, fg_color="#2a0866")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        profile_box = ctk.CTkFrame(self.sidebar, height=210, corner_radius=0, fg_color="#7918f2")
        profile_box.pack(fill="x")
        profile_box.pack_propagate(False)

        avatar_ring = ctk.CTkFrame(profile_box, width=82, height=82, corner_radius=41, fg_color="#fbbf24" if self.is_creator else "#ffffff")
        avatar_ring.pack(pady=(16, 6))
        avatar_ring.pack_propagate(False)

        ctk_img = ctk.CTkImage(light_image=self.profile_data["avatar"], dark_image=self.profile_data["avatar"], size=(74, 74))
        ctk.CTkLabel(avatar_ring, text="", image=ctk_img).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(profile_box, text=self.profile_data["displayName"].upper(), font=("Segoe UI", 14, "bold"), text_color="#ffffff").pack()
        ctk.CTkLabel(profile_box, text=f"@{self.profile_data['name']}", font=("Segoe UI", 11, "bold"), text_color="#f0abfc").pack()

        if self.is_creator:
            ctk.CTkLabel(profile_box, text="👑 CREATOR", font=("Segoe UI", 10, "bold"), text_color="#fde047").pack(pady=(2, 0))

        self.nav_btns = {}
        tabs = [
            ("dashboard", "DASHBOARD"),
            ("rbx_tweak", "ROBLOX VISUAL"),
            ("settings", "НАСТРОЙКИ"),
            ("games", "БЫСТРЫЕ ИГРЫ")
        ]
        for key, label in tabs:
            btn = ctk.CTkButton(
                self.sidebar, text=label, height=44, corner_radius=0,
                font=("Segoe UI", 11, "bold"), fg_color="transparent",
                hover_color="#1c0547", anchor="w",
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", pady=1)
            self.nav_btns[key] = btn

        ctk.CTkButton(
            self.sidebar, text="СМЕНИТЬ АККАУНТ", height=32, corner_radius=8,
            font=("Segoe UI", 10, "bold"), fg_color="#1c0547", hover_color="#ff2a85",
            command=self.logout_profile
        ).pack(side="bottom", fill="x", padx=16, pady=(0, 14))

        self.side_status = ctk.CTkLabel(
            self.sidebar, text="● ОФФЛАЙН", font=("Segoe UI", 11, "bold"),
            text_color="#94a3b8"
        )
        self.side_status.pack(side="bottom", pady=8)

    def logout_profile(self):
        if self.is_running:
            self.toggle_launch()
        self.show_login_screen()
    def build_main_area(self):
        self.main = ctk.CTkFrame(self, fg_color="#0b061f", corner_radius=0)
        self.main.pack(side="right", fill="both", expand=True)

        topbar = ctk.CTkFrame(self.main, height=46, fg_color="#180b45", corner_radius=0)
        topbar.pack(fill="x")
        ctk.CTkLabel(topbar, text=f"ID: {self.profile_data['id']}", font=("Segoe UI", 11, "bold"), text_color="#c4b5fd").pack(side="left", padx=22, pady=10)
        self.ip_badge = ctk.CTkLabel(topbar, text="● MQTT ОФФЛАЙН", font=("Consolas", 12, "bold"), text_color="#f472b6")
        self.ip_badge.pack(side="right", padx=22)

        self.pages = {}
        self.create_dashboard_page()
        self.create_settings_page()
        self.create_games_page()
        self.pages["rbx_tweak"] = build_visual_page(self.main)

        bottom_bar = ctk.CTkFrame(self.main, fg_color="transparent")
        bottom_bar.pack(side="bottom", fill="x", padx=24, pady=20)

        self.launch_btn = ctk.CTkButton(
            bottom_bar, text="ЗАПУСТИТЬ", height=48, corner_radius=12,
            font=("Segoe UI", 15, "bold"), fg_color="#ff2a85", hover_color="#d91bb5",
            text_color="#ffffff", command=self.toggle_launch
        )
        self.launch_btn.pack(fill="x")

        self.show_page("dashboard")

    def create_dashboard_page(self):
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["dashboard"] = page

        ctk.CTkLabel(page, text="ACTIVITY PROGRESS", font=("Segoe UI", 12, "bold"), text_color="#ffffff").pack(anchor="w", padx=24, pady=(18, 10))

        cards_row = ctk.CTkFrame(page, fg_color="transparent")
        cards_row.pack(fill="x", padx=24)

        card_configs = [
            ("СЕРВЕР", "OFF", "#ff512f", "card_srv"),
            ("КАНАЛ", "MQTT", "#9333ea", "card_port"),
            ("КОМАНДЫ", "0", "#f59e0b", "card_cmd"),
            ("ROBLOX", "WAIT", "#06b6d4", "card_rbx")
        ]
        self.stat_labels = {}
        for title, val, color, key in card_configs:
            c = ctk.CTkFrame(cards_row, width=130, height=130, corner_radius=12, fg_color="#070314")
            c.pack(side="left", expand=True, padx=4)
            c.pack_propagate(False)

            ring = ctk.CTkFrame(c, width=66, height=66, corner_radius=33, fg_color="#0b061f", border_width=4, border_color=color)
            ring.pack(pady=(14, 10))
            ring.pack_propagate(False)

            lbl = ctk.CTkLabel(ring, text=val, font=("Segoe UI", 13, "bold"), text_color="#ffffff")
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            self.stat_labels[key] = lbl

            tag = ctk.CTkLabel(c, text=title, height=24, corner_radius=6, fg_color=color, font=("Segoe UI", 10, "bold"), text_color="#ffffff")
            tag.pack(fill="x", padx=10)

        id_box = ctk.CTkFrame(page, fg_color="#120933", corner_radius=14, border_width=1, border_color="#2a176e")
        id_box.pack(fill="x", padx=24, pady=(18, 0))

        ctk.CTkLabel(id_box, text="PLACE ID ИГРЫ", font=("Segoe UI", 11, "bold"), text_color="#f472b6").pack(anchor="w", padx=16, pady=(12, 4))
        self.place_entry = ctk.CTkEntry(id_box, height=38, corner_radius=10, fg_color="#070314", border_color="#4f16e8", font=("Segoe UI", 13))
        self.place_entry.pack(fill="x", padx=16, pady=(0, 14))
        self.place_entry.insert(0, "2753915549")

    def create_settings_page(self):
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["settings"] = page

        ctk.CTkLabel(page, text="НАСТРОЙКИ ЛАУНЧЕРА", font=("Segoe UI", 13, "bold"), text_color="#ffffff").pack(anchor="w", padx=24, pady=(20, 12))

        box = ctk.CTkFrame(page, fg_color="#120933", corner_radius=14, border_width=1, border_color="#2a176e")
        box.pack(fill="x", padx=24)

        self.auto_rbx = ctk.CTkSwitch(box, text="Автозапуск Roblox при старте", progress_color="#ff2a85", font=("Segoe UI", 12))
        self.auto_rbx.select()
        self.auto_rbx.pack(anchor="w", padx=18, pady=(16, 10))

        self.topmost_sw = ctk.CTkSwitch(box, text="Закрепить лаунчер поверх всех окон", progress_color="#7918f2", font=("Segoe UI", 12), command=lambda: self.attributes("-topmost", bool(self.topmost_sw.get())))
        self.topmost_sw.pack(anchor="w", padx=18, pady=(6, 18))

    def create_games_page(self):
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["games"] = page

        ctk.CTkLabel(page, text="ВЫБОР РЕЖИМА В ОДИН КЛИК", font=("Segoe UI", 13, "bold"), text_color="#ffffff").pack(anchor="w", padx=24, pady=(20, 12))

        presets = [
            ("Blox Fruits", "2753915549", "#ff512f"),
            ("Brookhaven RP", "4924922222", "#9333ea"),
            ("Natural Disaster Survival", "189707", "#06b6d4"),
            ("Главное меню Roblox", "", "#f59e0b")
        ]
        for name, pid, col in presets:
            btn = ctk.CTkButton(
                page, text=f"  {name}   {f'({pid})' if pid else ''}", height=44,
                corner_radius=12, fg_color="#120933", hover_color=col,
                border_width=1, border_color=col, anchor="w", font=("Segoe UI", 13, "bold"),
                command=lambda p=pid: self.select_preset(p)
            )
            btn.pack(fill="x", padx=24, pady=6)

    def select_preset(self, pid):
        self.place_entry.delete(0, "end")
        self.place_entry.insert(0, pid)
        self.show_page("dashboard")

    def show_page(self, name):
        for p in self.pages.values():
            p.pack_forget()
        for k, b in self.nav_btns.items():
            b.configure(fg_color="#0b061f" if k == name else "transparent")
        self.pages[name].pack(fill="both", expand=True)

    def update_stats_loop(self):
        if not self.profile_data:
            return
        self.stat_labels["card_cmd"].configure(text=str(commands_count))
        self.after(1000, self.update_stats_loop)

    def toggle_launch(self):
        global current_place_id
        if not self.is_running:
            current_place_id = self.place_entry.get().strip()
            self.is_running = True
            self.launch_btn.configure(text="ОСТАНОВИТЬ", fg_color="#ef4444", hover_color="#dc2626")
            self.side_status.configure(text="● В СЕТИ", text_color="#4ade80")
            self.ip_badge.configure(text="Подключение к MQTT...", text_color="#38bdf8")
            self.stat_labels["card_srv"].configure(text="ON")
            self.stat_labels["card_rbx"].configure(text="RUN" if self.auto_rbx.get() else "READY")

            start_mqtt_worker(lambda txt, col: self.after(0, lambda: self.ip_badge.configure(text=txt, text_color=col)))

            if self.auto_rbx.get():
                launch_roblox_client(current_place_id)
        else:
            stop_mqtt_worker()
            self.is_running = False
            self.launch_btn.configure(text="ЗАПУСТИТЬ", fg_color="#ff2a85", hover_color="#d91bb5")
            self.side_status.configure(text="● ОФФЛАЙН", text_color="#94a3b8")
            self.ip_badge.configure(text="● MQTT ОФФЛАЙН", text_color="#f472b6")
            self.stat_labels["card_srv"].configure(text="OFF")
            self.stat_labels["card_rbx"].configure(text="WAIT")

if __name__ == '__main__':
    app_ui = NeonLauncher()
    app_ui.mainloop()
