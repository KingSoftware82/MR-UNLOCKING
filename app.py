import customtkinter as ctk
import subprocess
import threading
import re
import os

ctk.set_appearance_mode("dark")

class MrUnlockingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MR.UNLOCKING - USB Port Sharing")
        self.geometry("460x620")
        self.resizable(False, False)
        self.configure(fg_color="#070B19")

        self.bore_process = None
        self.is_running = False

        # --- HEADER ---
        header_frame = ctk.CTkFrame(self, fg_color="#0A1128", border_color="#00E5FF", border_width=2, corner_radius=12)
        header_frame.pack(pady=(15, 10), padx=15, fill="x")

        ctk.CTkLabel(header_frame, text="★ MR.UNLOCKING ★", font=("Arial Black", 22), text_color="#00E5FF").pack(pady=(10, 2))
        ctk.CTkLabel(header_frame, text="DIRECT USB PORT SHARING (NO VPN)", font=("Arial", 11, "bold"), text_color="#00FF9C").pack(pady=(0, 10))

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

        # Public Address
        ip_box = ctk.CTkFrame(info_frame, fg_color="#0D152E", border_color="#1E3A5F", border_width=1, corner_radius=10)
        ip_box.pack(side="left", expand=True, fill="both", padx=(5, 0))
        ctk.CTkLabel(ip_box, text="PUBLIC HOST", font=("Arial", 10, "bold"), text_color="#7FA1C3").pack(pady=(8, 0))
        self.ip_label = ctk.CTkLabel(ip_box, text="Not connected", font=("Arial", 12, "bold"), text_color="#00FF9C")
        self.ip_label.pack(pady=(4, 8))

        # --- START / STOP BUTTONS ---
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=12, padx=15, fill="x")

        self.start_btn = ctk.CTkButton(
            btn_frame, text="START", font=("Arial Black", 16), height=48, corner_radius=24,
            fg_color="#0052CC", hover_color="#0066FF", border_color="#00E5FF", border_width=2,
            command=self.start_server
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="STOP", font=("Arial Black", 16), height=48, corner_radius=24,
            fg_color="#007BFF", hover_color="#3399FF", border_color="#80D4FF", border_width=2,
            command=self.stop_server, state="disabled"
        )
        self.stop_btn.pack(side="left", expand=True, fill="x", padx=(8, 0))

        # --- STATUS MESSAGE ---
        self.msg_label = ctk.CTkLabel(self, text="Ready to share USB port (Free Edition)", font=("Arial", 11), text_color="#A0B4CC")
        self.msg_label.pack(pady=(0, 8))

        # --- USB STATUS TABLE ---
        table_frame = ctk.CTkFrame(self, fg_color="#0A1128", border_color="#1E3A5F", border_width=1, corner_radius=12)
        table_frame.pack(pady=5, padx=15, fill="both", expand=True)

        top_bar = ctk.CTkFrame(table_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=12, pady=(10, 5))
        ctk.CTkLabel(top_bar, text="ONLINE", font=("Arial Black", 13), text_color="#FFFFFF").pack(side="left")
        ctk.CTkButton(top_bar, text="REFRESH USB", width=90, height=24, font=("Arial", 10, "bold"),
                      fg_color="#0052CC", command=self.refresh_usb_list).pack(side="right")
        ctk.CTkLabel(top_bar, text="USB STATUS  ", font=("Arial Black", 12), text_color="#00E5FF").pack(side="right")

        # Table Headers
        hdr = ctk.CTkFrame(table_frame, fg_color="#111C3D", height=28)
        hdr.pack(fill="x", padx=8, pady=(0, 5))
        ctk.CTkLabel(hdr, text="#", width=30, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="left", padx=4)
        ctk.CTkLabel(hdr, text="BUS ID", width=70, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="left", padx=4)
        ctk.CTkLabel(hdr, text="DEVICE INFO", width=180, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="left", padx=4)
        ctk.CTkLabel(hdr, text="STATUS", width=80, font=("Arial", 11, "bold"), text_color="#7FA1C3").pack(side="right", padx=8)

        # 5 Slots
        self.rows = []
        for i in range(1, 6):
            row = ctk.CTkFrame(table_frame, fg_color="transparent", height=36)
            row.pack(fill="x", padx=8, pady=2)
            ctk.CTkLabel(row, text=str(i), width=30, font=("Arial", 12, "bold")).pack(side="left", padx=4)
            bus_lbl = ctk.CTkLabel(row, text="---", width=70, font=("Arial", 11))
            bus_lbl.pack(side="left", padx=4)
            dev_lbl = ctk.CTkLabel(row, text="---", width=180, font=("Arial", 11), anchor="w")
            dev_lbl.pack(side="left", padx=4)
            st_lbl = ctk.CTkLabel(row, text="WAITING", width=80, font=("Arial", 11, "bold"), text_color="#7FA1C3")
            st_lbl.pack(side="right", padx=8)
            self.rows.append((bus_lbl, dev_lbl, st_lbl))

    def start_server(self):
        if not os.path.exists("bore.exe"):
            self.msg_label.configure(text="Error: bore.exe is folder mein nahi mili!", text_color="#FF4B5C")
            return

        self.is_running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_label.configure(text="STARTING", text_color="#FFD700")
        self.msg_label.configure(text="Connecting to free tunnel...", text_color="#00E5FF")

        threading.Thread(target=self.run_tunnel, daemon=True).start()
        self.refresh_usb_list()

    def run_tunnel(self):
        try:
            # USBIP local port 3240 ko bore.pub par forward karna
            self.bore_process = subprocess.Popen(
                ["bore.exe", "local", "3240", "--to", "bore.pub"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            for line in self.bore_process.stdout:
                match = re.search(r"bore\.pub:(\d+)", line)
                if match:
                    port = match.group(1)
                    self.after(0, self.update_online_ui, port)
                    break
        except Exception as e:
            self.after(0, lambda: self.msg_label.configure(text=f"Error: {e}", text_color="#FF4B5C"))

    def update_online_ui(self, port):
        self.port_label.configure(text=port)
        self.status_label.configure(text="ONLINE", text_color="#00FF9C")
        self.ip_label.configure(text="bore.pub")
        self.msg_label.configure(text=f"Live! Share address: bore.pub:{port}", text_color="#00FF9C")

    def stop_server(self):
        self.is_running = False
        if self.bore_process:
            self.bore_process.terminate()
            self.bore_process = None
        self.port_label.configure(text="-----")
        self.status_label.configure(text="OFFLINE", text_color="#FF4B5C")
        self.ip_label.configure(text="Not connected")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.msg_label.configure(text="Server stopped.", text_color="#A0B4CC")

    def refresh_usb_list(self):
        # Local USB devices check karna (usbip list -l)
        try:
            output = subprocess.check_output(["usbip", "list", "-l"], text=True, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
            devices = re.findall(r"busid\s+([\d\-\.]+).*?\n\s+(.*)", output)
            for idx, (bus_lbl, dev_lbl, st_lbl) in enumerate(self.rows):
                if idx < len(devices):
                    bus_lbl.configure(text=devices[idx][0])
                    dev_lbl.configure(text=devices[idx][1][:24])
                    st_lbl.configure(text="READY", text_color="#00FF9C")
                else:
                    bus_lbl.configure(text="---")
                    dev_lbl.configure(text="---")
                    st_lbl.configure(text="WAITING", text_color="#7FA1C3")
        except Exception:
            self.msg_label.configure(text="Note: USB list ke liye usbip-win2 install karein.", text_color="#FFD700")

if __name__ == "__main__":
    app = MrUnlockingApp()
    app.mainloop()
