import os
import sys
import re
import io
import subprocess
import webbrowser
import socket
import threading
import time
import requests
from PIL import Image
import customtkinter as ctk
from tkinter import messagebox
import pyautogui
from flask import Flask, request, send_file
from werkzeug.serving import make_server
from visual_tab import build_visual_page

pyautogui.FAILSAFE = False
app = Flask(__name__)
server_instance = None
tunnel_process = None
current_place_id = "2753915549"
commands_count = 0

def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)

@app.route('/')
def index():
    return send_file(get_resource_path('index.html'))

def count_cmd():
    global commands_count
    commands_count += 1

@app.route('/action', methods=['POST'])
def handle_action():
    count_cmd()
    action = request.json.get('action')
    if action == 'open_roblox':
        launch_roblox_client(current_place_id)
        return "Запуск клиента Roblox..."
    elif action == 'jump':
        pyautogui.press('space')
        return "Прыжок (Space)"
    elif action == 'esc':
        pyautogui.press('esc')
        return "Нажато ESC"
    elif action == 'fullscreen':
        pyautogui.press('f11')
        return "Нажато F11"
    elif action == 'close_roblox':
        os.system('taskkill /f /im RobloxPlayerBeta.exe')
        return "Roblox закрыт"
    elif action == 'lclick':
        pyautogui.click()
        return "Левый клик"
    elif action == 'rclick':
        pyautogui.rightClick()
        return "Правый клик"
    elif action == 'scroll_up':
        pyautogui.scroll(350)
        return "Скролл вверх"
    elif action == 'scroll_down':
        pyautogui.scroll(-350)
        return "Скролл вниз"
    elif action == 'play_pause':
        pyautogui.press('playpause')
        return "Пауза / Плей"
    elif action == 'mute':
        pyautogui.press('volumemute')
        return "Звук переключен"
    elif action == 'vol_up':
        pyautogui.press('volumeup', presses=5)
        return "Громкость +10%"
    elif action == 'vol_down':
        pyautogui.press('volumedown', presses=5)
        return "Громкость -10%"
    elif action == 'win_d':
        pyautogui.hotkey('win', 'd')
        return "Окна свёрнуты"
    elif action == 'alt_f4':
        pyautogui.hotkey('alt', 'f4')
        return "Окно закрыто"
    elif action == 'screenshot':
        pyautogui.screenshot('screen_from_phone.png')
        return "Скриншот сохранён"
    elif action == 'lock':
        os.system('rundll32.exe user32.dll,LockWorkStation')
        return "ПК заблокирован"
    elif action == 'shutdown':
        os.system('shutdown /s /t 10')
        return "Выключение через 10 сек!"
    return "OK"

@app.route('/key', methods=['POST'])
def handle_key():
    count_cmd()
    k = request.json.get('key')
    pyautogui.keyDown(k)
    time.sleep(0.25)
    pyautogui.keyUp(k)
    return f"Клавиша {k.upper()}"

@app.route('/type', methods=['POST'])
def handle_type():
    count_cmd()
    txt = request.json.get('text', '')
    pyautogui.press('/')
    time.sleep(0.15)
    pyautogui.write(txt, interval=0.03)
    time.sleep(0.1)
    pyautogui.press('enter')
    return f"Отправлено в чат: {txt}"

@app.route('/mouse', methods=['POST'])
def handle_mouse():
    dx = request.json.get('dx', 0)
    dy = request.json.get('dy', 0)
    pyautogui.moveRel(dx, dy)
    return "OK"

@app.route('/custom', methods=['POST'])
def handle_custom():
    count_cmd()
    cmd = request.json.get('cmd', '').strip()
    if cmd.startswith('http://') or cmd.startswith('https://'):
        webbrowser.open(cmd)
        return f"Открыто: {cmd}"
    try:
        subprocess.Popen(cmd, shell=True)
        return f"Выполнено: {cmd}"
    except Exception as e:
        return f"Ошибка: {e}"

def start_public_tunnel(port, callback):
    global tunnel_process
    cf_path = get_resource_path("cloudflared.exe")
    if not os.path.exists(cf_path):
        callback(None)
        return
    try:
        tunnel_process = subprocess.Popen(
            [cf_path, "tunnel", "--url", f"http://127.0.0.1:{port}"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
        for line in tunnel_process.stdout:
            match = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
            if match:
                callback(match.group(0))
                break
    except Exception:
        callback(None)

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

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

class ServerThread(threading.Thread):
    def __init__(self, app, port):
        threading.Thread.__init__(self, daemon=True)
        self.server = make_server('0.0.0.0', port, app)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()
class NeonLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("ROBLOX NEON DASHBOARD")
        self.geometry("820x510")
        self.resizable(False, False)
        self.configure(fg_color="#0b061f")

        self.is_running = False
        self.local_ip = get_local_ip()
        self.profile_data = None

        self.show_login_screen()

    def show_login_screen(self):
        for w in self.winfo_children():
            w.destroy()

        self.login_frame = ctk.CTkFrame(self, fg_color="#0b061f")
        self.login_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.login_frame, width=380, height=340, corner_radius=20,
            fg_color="#140b38", border_width=2, border_color="#7918f2"
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        top_glow = ctk.CTkFrame(card, height=8, corner_radius=0, fg_color="#ff2a85")
        top_glow.pack(fill="x")

        ctk.CTkLabel(card, text="ВХОД В ROBLOX", font=("Segoe UI", 22, "bold"), text_color="#ffffff").pack(pady=(32, 6))
        ctk.CTkLabel(card, text="Введи свой никнейм для загрузки профиля", font=("Segoe UI", 12), text_color="#c4b5fd").pack(pady=(0, 24))

        self.nick_entry = ctk.CTkEntry(
            card, width=290, height=44, corner_radius=12,
            fg_color="#070314", border_color="#ff2a85", border_width=2,
            font=("Segoe UI", 14, "bold"), placeholder_text="Ник в Roblox..."
        )
        self.nick_entry.pack(pady=(0, 10))
        self.nick_entry.bind("<Return>", lambda e: self.start_login())

        self.login_status = ctk.CTkLabel(card, text="", font=("Segoe UI", 11, "bold"), text_color="#f472b6")
        self.login_status.pack(pady=(0, 12))

        self.login_btn = ctk.CTkButton(
            card, text="ВОЙТИ В ПРОФИЛЬ", width=290, height=46, corner_radius=12,
            font=("Segoe UI", 14, "bold"), fg_color="#7918f2", hover_color="#ff2a85",
            command=self.start_login
        )
        self.login_btn.pack()

    def start_login(self):
        nick = self.nick_entry.get().strip()
        if not nick:
            self.login_status.configure(text="Введи никнейм!", text_color="#ef4444")
            return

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

        profile_box = ctk.CTkFrame(self.sidebar, height=195, corner_radius=0, fg_color="#7918f2")
        profile_box.pack(fill="x")
        profile_box.pack_propagate(False)

        avatar_ring = ctk.CTkFrame(profile_box, width=82, height=82, corner_radius=41, fg_color="#ffffff")
        avatar_ring.pack(pady=(18, 8))
        avatar_ring.pack_propagate(False)

        ctk_img = ctk.CTkImage(light_image=self.profile_data["avatar"], dark_image=self.profile_data["avatar"], size=(74, 74))
        ctk.CTkLabel(avatar_ring, text="", image=ctk_img).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(profile_box, text=self.profile_data["displayName"].upper(), font=("Segoe UI", 14, "bold"), text_color="#ffffff").pack()
        ctk.CTkLabel(profile_box, text=f"@{self.profile_data['name']}", font=("Segoe UI", 11, "bold"), text_color="#f0abfc").pack()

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
        self.ip_badge = ctk.CTkLabel(topbar, text=f"http://{self.local_ip}:5000", font=("Consolas", 12, "bold"), text_color="#f472b6", cursor="hand2")
        self.ip_badge.pack(side="right", padx=22)
        self.ip_badge.bind("<Button-1>", self.copy_url_to_clipboard)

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

    def copy_url_to_clipboard(self, event=None):
        url = self.ip_badge.cget("text")
        if url.startswith("http"):
            self.clipboard_clear()
            self.clipboard_append(url)
            messagebox.showinfo("Скопировано", f"Ссылка скопирована в буфер обмена:\n{url}")

    def create_dashboard_page(self):
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        self.pages["dashboard"] = page

        ctk.CTkLabel(page, text="ACTIVITY PROGRESS", font=("Segoe UI", 12, "bold"), text_color="#ffffff").pack(anchor="w", padx=24, pady=(18, 10))

        cards_row = ctk.CTkFrame(page, fg_color="transparent")
        cards_row.pack(fill="x", padx=24)

        card_configs = [
            ("СЕРВЕР", "OFF", "#ff512f", "card_srv"),
            ("ПОРТ", "5000", "#9333ea", "card_port"),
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

        ctk.CTkLabel(page, text="НАСТРОЙКИ ПОДКЛЮЧЕНИЯ", font=("Segoe UI", 13, "bold"), text_color="#ffffff").pack(anchor="w", padx=24, pady=(20, 12))

        box = ctk.CTkFrame(page, fg_color="#120933", corner_radius=14, border_width=1, border_color="#2a176e")
        box.pack(fill="x", padx=24)

        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=16)
        ctk.CTkLabel(row, text="Порт локального сервера:", font=("Segoe UI", 13, "bold")).pack(side="left")
        self.port_entry = ctk.CTkEntry(row, width=90, height=34, fg_color="#070314", border_color="#ff2a85", justify="center", font=("Segoe UI", 13, "bold"))
        self.port_entry.pack(side="right")
        self.port_entry.insert(0, "5000")

        self.auto_rbx = ctk.CTkSwitch(box, text="Автозапуск Roblox при старте сервера", progress_color="#ff2a85", font=("Segoe UI", 12))
        self.auto_rbx.select()
        self.auto_rbx.pack(anchor="w", padx=18, pady=10)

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
        global server_instance, current_place_id, tunnel_process
        if not self.is_running:
            port_str = self.port_entry.get().strip()
            if not port_str.isdigit():
                messagebox.showerror("Ошибка", "Порт должен быть числом!")
                return
            port = int(port_str)
            current_place_id = self.place_entry.get().strip()
            try:
                server_instance = ServerThread(app, port)
                server_instance.start()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось запустить сервер:\n{e}")
                return

            self.is_running = True
            self.launch_btn.configure(text="ОСТАНОВИТЬ СЕРВЕР", fg_color="#ef4444", hover_color="#dc2626")
            self.side_status.configure(text="● В СЕТИ", text_color="#4ade80")
            self.ip_badge.configure(text="Генерация ссылки...", text_color="#38bdf8")
            self.stat_labels["card_srv"].configure(text="ON")
            self.stat_labels["card_port"].configure(text=str(port))
            self.stat_labels["card_rbx"].configure(text="RUN" if self.auto_rbx.get() else "READY")

            threading.Thread(
                target=start_public_tunnel,
                args=(port, lambda url: self.after(0, lambda: self.ip_badge.configure(text=url if url else f"http://{self.local_ip}:{port}", text_color="#4ade80"))),
                daemon=True
            ).start()

            if self.auto_rbx.get():
                launch_roblox_client(current_place_id)
        else:
            if server_instance:
                server_instance.shutdown()
                server_instance = None
            if tunnel_process:
                tunnel_process.terminate()
                tunnel_process = None
            self.is_running = False
            self.launch_btn.configure(text="ЗАПУСТИТЬ", fg_color="#ff2a85", hover_color="#d91bb5")
            self.side_status.configure(text="● ОФФЛАЙН", text_color="#94a3b8")
            self.ip_badge.configure(text=f"http://{self.local_ip}:5000", text_color="#f472b6")
            self.stat_labels["card_srv"].configure(text="OFF")
            self.stat_labels["card_rbx"].configure(text="WAIT")

if __name__ == '__main__':
    app_ui = NeonLauncher()
    app_ui.mainloop()
