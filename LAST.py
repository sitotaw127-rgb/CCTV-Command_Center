import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
from requests.auth import HTTPDigestAuth
import xml.etree.ElementTree as ET
from datetime import datetime
import threading
import csv
import json
import os
import sys


def get_config_path():
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "cctv_config.json")


class NVRTelegramMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CCTV Command Center - Telegram Alert & Auto-Scan")
        self.root.geometry("1100x740")
        self.root.configure(bg="#0f172a")

        self.config_file = get_config_path()
        self.auto_scanning = False
        self.timer_id = None
        self.offline_cameras = []
        self.alerted_channels = set()

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#1e293b",
            foreground="#f8fafc",
            rowheight=30,
            fieldbackground="#1e293b",
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#334155",
            foreground="#38bdf8",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=6,
        )
        style.map("Treeview", background=[("selected", "#0284c7")])

        # 1. ራስጌ
        header = tk.Frame(root, bg="#1e293b", height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(
            header,
            text="🛡️ CCTV NETWORK COMMAND CENTER (WITH TELEGRAM ALERTS)",
            font=("Segoe UI", 14, "bold"),
            bg="#1e293b",
            fg="#38bdf8",
        ).pack(side=tk.LEFT, padx=20, pady=15)

        # 2. የNVR መገናኛ ካርድ
        conn_card = tk.Frame(
            root,
            bg="#1e293b",
            padx=15,
            pady=10,
            highlightbackground="#334155",
            highlightthickness=1,
        )
        conn_card.pack(fill=tk.X, padx=20, pady=(12, 5))

        tk.Label(
            conn_card,
            text="🌐 NVR IP:",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#e2e8f0",
        ).grid(row=0, column=0, padx=5)
        self.ip_entry = tk.Entry(
            conn_card,
            font=("Segoe UI", 10),
            width=16,
            bg="#0f172a",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.ip_entry.insert(0, "192.168.1.248")
        self.ip_entry.grid(row=0, column=1, padx=6, ipady=3)

        tk.Label(
            conn_card,
            text="👤 User:",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#e2e8f0",
        ).grid(row=0, column=2, padx=5)
        self.user_entry = tk.Entry(
            
            conn_card,
            font=("Segoe UI", 10),
            width=12,
            bg="#0f172a",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.user_entry.insert(0, "admin")
        self.user_entry.grid(row=0, column=3, padx=6, ipady=3)

        tk.Label(
            conn_card,
            text="🔑 Pass:",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#e2e8f0",
        ).grid(row=0, column=4, padx=5)
        self.pass_entry = tk.Entry(
            conn_card,
            font=("Segoe UI", 10),
            width=14,
            show="*",
            bg="#0f172a",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.pass_entry.grid(row=0, column=5, padx=6, ipady=3)

        tk.Button(
            conn_card,
            text="🔍 please scan now",
            font=("Segoe UI", 10, "bold"),
            bg="#0284c7",
            fg="white",
            relief=tk.FLAT,
            padx=14,
            pady=3,
            cursor="hand2",
            command=self.start_scan_thread,
        ).grid(row=0, column=6, padx=12)

        # 3. የTelegram Bot ማስተካከያ ካርድ
        tg_card = tk.Frame(
            root,
            bg="#1e293b",
            padx=15,
            pady=10,
            highlightbackground="#0ea5e9",
            highlightthickness=1,
        )
        tg_card.pack(fill=tk.X, padx=20, pady=5)

        tk.Label(
            tg_card,
            text="✈️ Bot Token:",
            font=("Segoe UI", 9, "bold"),
            bg="#1e293b",
            fg="#38bdf8",
        ).grid(row=0, column=0, padx=5)
        self.tg_token_entry = tk.Entry(
            tg_card,
            font=("Segoe UI", 9),
            width=36,
            bg="#0f172a",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.tg_token_entry.grid(row=0, column=1, padx=6, ipady=3)

        tk.Label(
            tg_card,
            text="🆔 Chat ID:",
            font=("Segoe UI", 9, "bold"),
            bg="#1e293b",
            fg="#38bdf8",
        ).grid(row=0, column=2, padx=5)
        self.tg_chat_entry = tk.Entry(
            tg_card,
            font=("Segoe UI", 9),
            width=15,
            bg="#0f172a",
            fg="white",
            insertbackground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.tg_chat_entry.grid(row=0, column=3, padx=6, ipady=3)

        tk.Button(
            tg_card,
            text="📩 (Test Telegram)",
            font=("Segoe UI", 9, "bold"),
            bg="#0369a1",
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=3,
            cursor="hand2",
            command=self.test_telegram,
        ).grid(row=0, column=4, padx=6)

        tk.Button(
            tg_card,
            text="💾 አስቀምጥ (Save)",
            font=("Segoe UI", 9, "bold"),
            bg="#16a34a",
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=3,
            cursor="hand2",
            command=lambda: self.save_settings(show_popup=True),
        ).grid(row=0, column=5, padx=6)

        # 4. የሰዓት መቆጣጠሪያ ካርድ
        timer_card = tk.Frame(
            root,
            bg="#1e293b",
            padx=15,
            pady=8,
            highlightbackground="#334155",
            highlightthickness=1,
        )
        timer_card.pack(fill=tk.X, padx=20, pady=5)

        tk.Label(
            timer_card,
            text="⏱️ Auto-Scan ሰዓት:",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#e2e8f0",
        ).pack(side=tk.LEFT, padx=5)
        self.intervals = {
            "በየ 15 ሰከንዱ (15 Seconds)": 15000,
            "በየ 30 ሰከንዱ (30 Seconds)": 30000,
            "በየ 1 ደቂቃው (1 Minute)": 60000,
            "በየ 5 ደቂቃው (5 Minutes)": 300000,
            "በየ 10 ደቂቃው (10 Minutes)": 600000,
        }
        self.interval_combo = ttk.Combobox(
            timer_card,
            values=list(self.intervals.keys()),
            state="readonly",
            width=25,
            font=("Segoe UI", 10),
        )
        self.interval_combo.current(1)
        self.interval_combo.pack(side=tk.LEFT, padx=10)

        self.auto_btn = tk.Button(
            timer_card,
            text="▶️ Auto-Scan አስጀምር",
            font=("Segoe UI", 9, "bold"),
            bg="#16a34a",
            fg="white",
            relief=tk.FLAT,
            padx=14,
            pady=3,
            cursor="hand2",
            command=self.toggle_auto_scan,
        )
        self.auto_btn.pack(side=tk.LEFT, padx=8)

        self.status_lbl = tk.Label(
            timer_card,
            text="● ቆሟል (Manual Mode)",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#94a3b8",
        )
        self.status_lbl.pack(side=tk.RIGHT, padx=10)

        # 5. KPI ካርዶች
        kpi_frame = tk.Frame(root, bg="#0f172a")
        kpi_frame.pack(fill=tk.X, padx=20, pady=8)

        c1 = tk.Frame(
            kpi_frame,
            bg="#1e293b",
            padx=18,
            pady=8,
            highlightbackground="#38bdf8",
            highlightthickness=1,
        )
        c1.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        tk.Label(
            c1,
            text="ጠቅላላ ቻናሎች (TOTAL)",
            font=("Segoe UI", 9, "bold"),
            bg="#1e293b",
            fg="#94a3b8",
        ).pack(anchor="w")
        self.total_val = tk.Label(
            c1, text="0", font=("Segoe UI", 18, "bold"), bg="#1e293b", fg="#38bdf8"
        )
        self.total_val.pack(anchor="w")

        c2 = tk.Frame(
            kpi_frame,
            bg="#1e293b",
            padx=18,
            pady=8,
            highlightbackground="#22c55e",
            highlightthickness=1,
        )
        c2.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Label(
            c2,
            text="የሚሰሩ (ONLINE)",
            font=("Segoe UI", 9, "bold"),
            bg="#1e293b",
            fg="#94a3b8",
        ).pack(anchor="w")
        self.online_val = tk.Label(
            c2, text="0", font=("Segoe UI", 18, "bold"), bg="#1e293b", fg="#22c55e"
        )
        self.online_val.pack(anchor="w")

        c3 = tk.Frame(
            kpi_frame,
            bg="#1e293b",
            padx=18,
            pady=8,
            highlightbackground="#ef4444",
            highlightthickness=1,
        )
        c3.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Label(
            c3,
            text="የጠፉ (OFFLINE)",
            font=("Segoe UI", 9, "bold"),
            bg="#1e293b",
            fg="#94a3b8",
        ).pack(anchor="w")
        self.offline_val = tk.Label(
            c3, text="0", font=("Segoe UI", 18, "bold"), bg="#1e293b", fg="#ef4444"
        )
        self.offline_val.pack(anchor="w")

        tk.Button(
            kpi_frame,
            text="📄 የጠፉ ካሜራዎችን ሪፖርት አውጣ\n(Export Offline Report)",
            font=("Segoe UI", 9, "bold"),
            bg="#dc2626",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            command=self.export_offline_report,
        ).pack(side=tk.RIGHT, padx=(8, 0))

        # 6. ሠንጠረዥ
        table_card = tk.Frame(
            root,
            bg="#1e293b",
            padx=12,
            pady=12,
            highlightbackground="#334155",
            highlightthickness=1,
        )
        table_card.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 15))

        cols = ("Channel", "Name", "Status", "IP_Address", "Checked_Time")
        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", height=13)
        headers = [
            "ቻናል (Channel)",
            "የካሜራ ስም",
            "ሁኔታ (Status)",
            "የካሜራ IP",
            "የተፈተሸበት ሰዓት",
        ]
        widths = (140, 180, 190, 190, 200)

        for c, h, w in zip(cols, headers, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")

        self.tree.tag_configure("online", foreground="#22c55e")
        self.tree.tag_configure("offline", foreground="#ef4444")

        y_scroll = ttk.Scrollbar(
            table_card, orient=tk.VERTICAL, command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=y_scroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # ቀድሞ የተቀመጠ መረጃ ካለ መጫን እና አፑ ሲዘጋ በራሱ እንዲያስቀምጥ ማገናኘት
        self.load_settings()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def load_settings(self):
        if not os.path.exists(self.config_file):
            return
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("nvr_ip"):
                self.ip_entry.delete(0, tk.END)
                self.ip_entry.insert(0, data["nvr_ip"])
            if data.get("user"):
                self.user_entry.delete(0, tk.END)
                self.user_entry.insert(0, data["user"])
            if data.get("tg_token"):
                self.tg_token_entry.delete(0, tk.END)
                self.tg_token_entry.insert(0, data["tg_token"])
            if data.get("tg_chat_id"):
                self.tg_chat_entry.delete(0, tk.END)
                self.tg_chat_entry.insert(0, data["tg_chat_id"])
            if data.get("interval") in self.intervals:
                self.interval_combo.set(data["interval"])
        except Exception:
            pass

    def save_settings(self, show_popup=False):
        data = {
            "nvr_ip": self.ip_entry.get().strip(),
            "user": self.user_entry.get().strip(),
            "tg_token": self.tg_token_entry.get().strip(),
            "tg_chat_id": self.tg_chat_entry.get().strip(),
            "interval": self.interval_combo.get(),
        }
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            if show_popup:
                messagebox.showinfo(
                    "ተቀምጧል", "NVR IP፣ Bot Token እና Chat ID በተሳካ ሁኔታ ተቀምጠዋል!"
                )
        except Exception as e:
            if show_popup:
                messagebox.showerror("ስህተት", f"ማስቀመጥ አልተቻለም፦\n{e}")

    def on_closing(self):
        self.save_settings(show_popup=False)
        self.root.destroy()

    # 7. የTelegram መልዕክት መላኪያ ፋንክሽን
    def send_telegram_msg(self, text_msg):
        token = self.tg_token_entry.get().strip()
        chat_id = self.tg_chat_entry.get().strip()
        if not token or not chat_id:
            return False, "Token ወይም Chat ID አልገባም"
        base = "https://" + "api." + "telegram.org"
        url = f"{base}/bot{token}/sendMessage"
        try:
            r = requests.post(
                url, data={"chat_id": chat_id, "text": text_msg}, timeout=6
            )
            if r.status_code == 200:
                return True, "ተልኳል"
            return False, f"Telegram Error: {r.text}"
        except Exception as e:
            return False, str(e)

    def test_telegram(self):
        self.save_settings(show_popup=False)
        ok, msg = self.send_telegram_msg(
            "✅ ሰላም! የCCTV መቆጣጠሪያ አፕ ከTelegram ጋር በትክክል ተገናኝቷል።"
        )
        if ok:
            messagebox.showinfo("ተሳክቷል", "የሙከራ መልዕክት ወደ እርስዎ Telegram ተልኳል!")
        else:
            messagebox.showerror("ስህተት", f"መልዕክት መላክ አልተቻለም፦\n{msg}")

    def toggle_auto_scan(self):
        if not self.auto_scanning:
            if not self.ip_entry.get().strip() or not self.pass_entry.get().strip():
                messagebox.showwarning(
                    "ያልተሟላ መረጃ", "እባክዎ መጀመሪያ የNVR IP እና Password ያስገቡ!"
                )
                return
            self.save_settings(show_popup=False)
            self.auto_scanning = True
            self.auto_btn.config(text="⏹️ Auto-Scan አቁም", bg="#dc2626")
            label = self.interval_combo.get()
            self.status_lbl.config(text=f"● በራሱ እየፈተሸ ነው ({label})", fg="#22c55e")
            self.run_auto_scan()
        else:
            self.auto_scanning = False
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.auto_btn.config(text="▶️ Auto-Scan አስጀምር", bg="#16a34a")
            self.status_lbl.config(text="● ቆሟል (Manual Mode)", fg="#94a3b8")

    def run_auto_scan(self):
        if not self.auto_scanning:
            return
        self.start_scan_thread()
        delay = self.intervals[self.interval_combo.get()]
        self.timer_id = self.root.after(delay, self.run_auto_scan)

    def start_scan_thread(self):
        self.save_settings(show_popup=False)
        threading.Thread(target=self.scan_nvr, daemon=True).start()

    def scan_nvr(self):
        ip = self.ip_entry.get().strip()
        user = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()
        if not ip or not user or not password:
            self.root.after(
                0,
                lambda: messagebox.showwarning(
                    "ያልተሟላ መረጃ", "እባክዎ NVR IP፣ User እና Pass ያስገቡ!"
                ),
            )
            return

        url = f"http://{ip}/ISAPI/ContentMgmt/InputProxy/channels/status"
        try:
            r = requests.get(url, auth=HTTPDigestAuth(user, password), timeout=8)
            r.raise_for_status()
            root_xml = ET.fromstring(r.content)
        except Exception as e:
            self.root.after(
                0,
                lambda err=e: messagebox.showerror(
                    "ስህተት", f"ወደ NVR ({ip}) መገናኘት አልተቻለም፦\n{err}"
                ),
            )
            return

        ns = (
            {"ns": root_xml.tag.split("}")[0].strip("{")} if "}" in root_xml.tag else {}
        )
        channels = (
            root_xml.findall(".//ns:InputProxyChannelStatus", ns)
            if ns
            else root_xml.findall(".//InputProxyChannelStatus")
        )

        def get_text(elem, tag):
            found = elem.find(f".//ns:{tag}", ns) if ns else elem.find(f".//{tag}")
            return found.text.strip() if found is not None and found.text else ""

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = []
        offline_list = []
        online_count = 0

        for ch in channels:
            ch_id = get_text(ch, "id")
            online = get_text(ch, "online").lower() == "true"
            cam_ip = get_text(ch, "ipAddress") or "-"
            cam_name = f"Camera {ch_id}"
            if online:
                online_count += 1
                status_text = "✅ Online (ይሰራል)"
                tag = "online"
                self.alerted_channels.discard(ch_id)
            else:
                status_text = "❌ Offline (አይሰራም)"
                tag = "offline"
                row_data = (f"Channel {ch_id}", cam_name, status_text, cam_ip, now_str)
                offline_list.append(row_data)
                if ch_id not in self.alerted_channels:
                    self.alerted_channels.add(ch_id)
                    if (
                        self.tg_token_entry.get().strip()
                        and self.tg_chat_entry.get().strip()
                    ):
                        self.send_telegram_msg(
                            f"⚠️ ማስጠንቀቂያ: {cam_name} (Channel {ch_id}, IP: {cam_ip}) ጠፍቷል!\nሰዓት: {now_str}"
                        )
            rows.append(
                ((f"Channel {ch_id}", cam_name, status_text, cam_ip, now_str), tag)
            )

        self.offline_cameras = offline_list
        self.root.after(
            0, lambda: self.update_ui(rows, online_count, len(offline_list))
        )

    def update_ui(self, rows, online_count, offline_count):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for values, tag in rows:
            self.tree.insert("", tk.END, values=values, tags=(tag,))
        self.total_val.config(text=str(len(rows)))
        self.online_val.config(text=str(online_count))
        self.offline_val.config(text=str(offline_count))

    def export_offline_report(self):
        if not self.offline_cameras:
            messagebox.showinfo("መረጃ", "ለጊዜው የጠፋ (Offline) ካሜራ የለም።")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"offline_cameras_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        )
        if not file_path:
            return
        with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["Channel", "Camera Name", "Status", "IP Address", "Checked Time"]
            )
            writer.writerows(self.offline_cameras)
        messagebox.showinfo("ተሳክቷል", f"ሪፖርቱ ተቀምጧል፦\n{file_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = NVRTelegramMonitorApp(root)
    root.mainloop()
