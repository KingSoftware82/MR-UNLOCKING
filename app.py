import customtkinter as ctk
import subprocess
import threading
import shutil
import time
import re
import os
import sys

ctk.set_appearance_mode("dark")

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

def get_usbipd_path():
    path = shutil.which("usbipd")
    if path:
        return path
    default_path = r"C:\Program Files\usbipd-win\usbipd.exe"
    if os.path.exists(default_path):
        return default_path
    return None

class MrUnlockingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MR.UNLOCKING - 1-Click USB Port Sharing")
        self.geometry("480x640")
        self.resizable(False, False)
        self.configure(fg_color="#070B19")

        self.bore_process = None
        self.is_running = False
        self.app_alive = True

        # --- HEADER ---
        header_frame = ctk.CTkFrame(self, fg_color="#0A1128", border_color="#00E5FF", border_width=2, corner_radius=12)
        header_frame.pack(pady=(15, 10), padx=15, fill="x")

        ctk.CTkLabel(header_frame, text="★ MR.UNLOCKING ★", font=("Arial Black", 22), text_color="#00E5FF").pack(pady=(10, 2))
        ctk.CTkLabel(header_frame, text="1-CLICK USB PORT SHARING (NO VPN)", font=("Arial", 11, "bold"), text_color="#00FF9C").pack(pady=(0, 10))

        # --- INFO CARDS ---
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.pack(pady=8, padx=15, fill="x")

        # Server Port
        port_box = ctk.CTkFrame(info_frame, fg_color="#0D152E", border_color="#1E3A5F", border_width=1, corner_radius=10)
        port_box.pack(side="left", expand=True, fill="both", padx=(0, 5))
        ctk.CTkLabel(port_box, text="SERVER PORT", font=("Arial", 10, "bold"), text_color="#7FA1C3").pack(pady=(8, 0))
        self.port_label = ctk.CTkLabel(port_box, text="-----", font=("Arial Black", 18), text_color="#FFFFFF")
        self.port_label.pack(pady=(2, 8))

        # Server Status
        status_box = ctk.CTkFrame(info_frame, fg_color="#0D152E", border_color="#1E3A5F", border_width=1, corner_radius=10)
        status_box.pack(side="left", expand=True, fill="both", padx=5)
        ctk.CTkLabel(status_box, text="SERVER", font=("Arial", 10, "bold"), text_color="#7FA1C3").pack(pady=(8, 0))
        self.status_label = ctk.CTkLabel(status_box, text="OFFLINE", font=("Arial Black", 16), text_color="#FF4B5C")
        self.status_label.pack(pady=(2, 8))

        # Public Host
        ip_box = ctk.CTkFrame(info_frame, fg_color="#0D152E", border_color="#1E3A5F", border_width=1, corner_radius=10)
        ip_box.pack(side="left", expand=True, fill="both", padx=(5, 0))
        ctk.CTkLabel(ip_box, text="PUBLIC HOST", font=("Arial", 10, "bold"), text_color="#7FA1C3").pack(pady=(8, 0))
        self.ip_label = ctk.CTkLabel(ip_box, text="Not connected", font=("Arial", 12, "bold"), text_color="#00FF9C")
        self.ip_label.pack(pady=(4, 8))

        # --- START / STOP SERVER BUTTONS ---
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=10, padx=15, fill="x")

        self.start_btn = ctk.CTkButton(
            btn_frame, text="START SERVER", font=("Arial Black", 15), height=46, corner_radius=23,
            fg_color="#0052CC", hover_color="#0066FF", border_color="#00E5FF", border_width=2,
            command=self.start_server
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="STOP SERVER", font=("Arial Black", 15), height=46, corner_radius=23,
            fg_color="#B3002D", hover_color="#D90036", border_color="#FF4B5C", border_width=2,
            command=self.stop_server, state="disabled"
        )
        self.stop_btn.pack(side="left", expand=True, fill="x", padx=(8, 0))

        # --- STATUS MESSAGE ---
        self.msg_label = ctk.CTkLabel(self, text="1. Click START SERVER   2. Click SHARE on your device", font=("Arial", 11), text_color="#A0B4CC")
        self.msg_label.pack(pady=(0, 8))

        # --- USB DEVICES TABLE ---
        table_frame = ctk.CTkFrame(self, fg_color="#0A1128", border_color="#1E3A5F", border_width=1, corner_radius=12)
        table_frame.pack(pady=5, padx=15, fill="both", expand=True)

        top_bar = ctk.CTkFrame(table_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=12, pady=(10, 5))
        ctk.CTkLabel(top_bar, text="CONNECTED USB DEVICES", font=("Arial Black", 12), text_color="#00E5FF").pack(side="left")
        ctk.CTkLabel(top_bar, text="AUTO-SCAN ON", font=("Arial", 10, "bold"), text_color="#00FF9C").pack(side="right")

        # Table Headers
        hdr = ctk.CTkFrame(table_frame, fg_color="#111C3D", height=28)
        hdr.pack(fill="x", padx=8, pady=(0, 5))
        ctk.CTkLabel(hdr, text="BUSID", width=55, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="left", padx=4)
        ctk.CTkLabel(hdr, text="DEVICE NAME", width=230, font=("Arial", 11, "bold"), text_color="#7FA1C3", anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(hdr, text="1-CLICK", width=85, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="right", padx=8)

        # 5 Device Slots with 1-Click Share/Stop Button
        self.rows = []
        for _ in range(5):
            row = ctk.CTkFrame(table_frame, fg_color="transparent", height=42)
            row.pack(fill="x", padx=8, pady=3)
            bus_lbl = ctk.CTkLabel(row, text="---", width=55, font=("Arial", 11, "bold"), text_color="#7FA1C3")
            bus_lbl.pack(side="left", padx=4)
            dev_lbl = ctk.CTkLabel(row, text="Waiting for USB...", width=230, font=("Arial", 11), anchor="w", text_color="#7FA1C3")
            dev_lbl.pack(side="left", padx=4)
            act_btn = ctk.CTkButton(
                row, text="SHARE", width=85, height=30, font=("Arial", 11, "bold"),
                fg_color="#1E3A5F", text_color="#7FA1C3", state="disabled"
            )
            act_btn.pack(side="right", padx=6)
            self.rows.append((bus_lbl, dev_lbl, act_btn))

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        threading.Thread(target=self.auto_scan_loop, daemon=True).start()

    def start_server(self):
        bore_path = os.path.join(get_base_dir(), "bore.exe")
        if not os.path.exists(bore_path):
            self.msg_label.configure(text="Error: bore.exe is folder mein nahi mili!", text_color="#FF4B5C")
            return

        self.is_running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_label.configure(text="STARTING", text_color="#FFD700")
        self.msg_label.configure(text="Connecting to free tunnel...", text_color="#00E5FF")

        threading.Thread(target=self.run_tunnel, args=(bore_path,), daemon=True).start()

    def run_tunnel(self, bore_path):
        try:
            self.bore_process = subprocess.Popen(
                [bore_path, "local", "3240", "--to", "bore.pub"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            for line in self.bore_process.stdout:
                if not self.is_running:
                    break
                match = re.search(r"bore\.pub:(\d+)", line)
                if match:
                    port = match.group(1)
                    self.after(0, self.update_online_ui, port)
                    break
        except Exception as e:
            self.after(0, lambda: self.msg_label.configure(text=f"Tunnel Error: {e}", text_color="#FF4B5C"))

    def update_online_ui(self, port):
        self.port_label.configure(text=port)
        self.status_label.configure(text="ONLINE", text_color="#00FF9C")
        self.ip_label.configure(text="bore.pub")
        self.msg_label.configure(text=f"LIVE! Client mein bore.pub aur Port {port} dalein", text_color="#00FF9C")

    def stop_server(self):
        self.is_running = False
        if self.bore_process:
            self.bore_process.terminate()
            self.bore_process = None

        usbipd = get_usbipd_path()
        if usbipd:
            threading.Thread(
                target=lambda: subprocess.run([usbipd, "unbind", "--all"], creationflags=subprocess.CREATE_NO_WINDOW),
                daemon=True
            ).start()

        self.port_label.configure(text="-----")
        self.status_label.configure(text="OFFLINE", text_color="#FF4B5C")
        self.ip_label.configure(text="Not connected")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.msg_label.configure(text="Server stopped & all USB ports unshared.", text_color="#A0B4CC")

    def auto_scan_loop(self):
        while self.app_alive:
            usbipd = get_usbipd_path()
            if not usbipd:
                self.after(0, lambda: self.msg_label.configure(
                    text="Error: usbipd-win (.msi) install karke PC restart karein!", text_color="#FF4B5C"
                ))
            else:
                try:
                    output = subprocess.check_output(
                        [usbipd, "list"], text=True, stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    devices = re.findall(
                        r"^\s*(\d+-[\d\.]+)\s+[0-9a-fA-F]{4}:[0-9a-fA-F]{4}\s+(.+?)\s+(Not shared|Shared(?:\s*\(forced\))?|Attached)\s*$",
                        output, re.MULTILINE
                    )
                    self.after(0, self.update_table_ui, devices)
                except Exception:
                    pass
            time.sleep(2.5)

    def update_table_ui(self, devices):
        for idx, (bus_lbl, dev_lbl, act_btn) in enumerate(self.rows):
            if idx < len(devices):
                bus_id, dev_name, state = devices[idx]
                bus_lbl.configure(text=bus_id, text_color="#FFFFFF")
                dev_lbl.configure(text=dev_name.strip()[:30], text_color="#FFFFFF")

                if "Shared" in state or "Attached" in state:
                    act_btn.configure(
                        text="STOP", state="normal",
                        fg_color="#B3002D", hover_color="#D90036", text_color="#FFFFFF",
                        command=lambda b=bus_id, btn=act_btn: self.toggle_usb_share(b, False, btn)
                    )
                else:
                    act_btn.configure(
                        text="SHARE", state="normal",
                        fg_color="#008040", hover_color="#00A352", text_color="#FFFFFF",
                        command=lambda b=bus_id, btn=act_btn: self.toggle_usb_share(b, True, btn)
                    )
            else:
                bus_lbl.configure(text="---", text_color="#7FA1C3")
                dev_lbl.configure(text="Waiting for USB...", text_color="#7FA1C3")
                act_btn.configure(text="SHARE", state="disabled", fg_color="#1E3A5F", text_color="#7FA1C3")

    def toggle_usb_share(self, bus_id, do_share, btn):
        btn.configure(state="disabled", text="WAIT...")
        threading.Thread(target=self.usb_worker, args=(bus_id, do_share), daemon=True).start()

    def usb_worker(self, bus_id, do_share):
        usbipd = get_usbipd_path()
        if not usbipd:
            return
        try:
            if do_share:
                res = subprocess.run(
                    [usbipd, "bind", "--busid", bus_id],
                    capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
                )
                if res.returncode != 0:
                    res = subprocess.run(
                        [usbipd, "bind", "--force", "--busid", bus_id],
                        capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
                    )
                if res.returncode == 0:
                    self.after(0, lambda: self.msg_label.configure(
                        text=f"USB {bus_id} SHARED! Ab client PC connect kar sakta hai.", text_color="#00FF9C"
                    ))
                else:
                    self.after(0, lambda: self.msg_label.configure(
                        text="Share failed! Tool ko Run as Administrator chalayein.", text_color="#FF4B5C"
                    ))
            else:
                subprocess.run(
                    [usbipd, "unbind", "--busid", bus_id],
                    capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
                )
                self.after(0, lambda: self.msg_label.configure(
                    text=f"USB {bus_id} STOP (unshared) ho gaya.", text_color="#FFD700"
                ))
        except Exception as e:
            self.after(0, lambda: self.msg_label.configure(text=f"Error: {e}", text_color="#FF4B5C"))

    def on_close(self):
        self.app_alive = False
        self.stop_server()
        self.destroy()

if __name__ == "__main__":
    app = MrUnlockingApp()
    app.mainloop()
