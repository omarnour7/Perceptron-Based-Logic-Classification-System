import customtkinter as ctk
from tkinter import messagebox
import serial
import serial.tools.list_ports
import threading
import time

ctk.set_appearance_mode("Dark") 
ctk.set_default_color_theme("blue")

class ConfigToolGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Perceptron Logic Configuration & Simulation")
        self.geometry("600x750") 
        
        self.ser = None
        self.connected = False
        self.running = False
        self.reading_thread = None

        self.presets = {
            "AND Gate (w1=0.5, w2=0.5, b=-0.7)": "W,0.5,0.5,-0.7",
            "OR Gate (w1=0.5, w2=0.5, b=-0.3)": "W,0.5,0.5,-0.3",
            "NAND Gate (w1=-0.5, w2=-0.5, b=0.7)": "W,-0.5,-0.5,0.7",
            "NOR Gate (w1=-0.5, w2=-0.5, b=0.3)": "W,-0.5,-0.5,0.3",
        }
        
        self.create_widgets()
        self.list_ports()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # --- Connection Frame ---
        conn_frame = ctk.CTkFrame(self)
        conn_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(conn_frame, text="Serial Port Settings", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=5, pady=(10, 15), sticky="w", padx=15)
        ctk.CTkLabel(conn_frame, text="Port:").grid(row=1, column=0, padx=(15, 5), pady=10, sticky="w")
        
        self.port_combo = ctk.CTkComboBox(conn_frame, width=150, state="readonly", values=["No Ports Found"], command=lambda *args: None)
        self.port_combo.grid(row=1, column=1, padx=5, sticky="w")
        
        self.refresh_btn = ctk.CTkButton(conn_frame, text="Refresh", width=80, command=self.list_ports)
        self.refresh_btn.grid(row=1, column=2, padx=5)
        
        self.connect_btn = ctk.CTkButton(conn_frame, text="Connect", width=80, command=self.toggle_connection, fg_color="green", hover_color="#006400")
        self.connect_btn.grid(row=1, column=3, padx=5)
        
        self.status_label = ctk.CTkLabel(conn_frame, text="Status: Disconnected", text_color="red")
        self.status_label.grid(row=1, column=4, padx=10)
        
        conn_frame.grid_columnconfigure(4, weight=1)

        # --- Configuration Frame ---
        config_frame = ctk.CTkFrame(self)
        config_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(config_frame, text="Logic Gate Configuration", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(10, 15))
        ctk.CTkLabel(config_frame, text="Select Logic Pattern to Load:").pack(pady=5)
        
        self.preset_combo = ctk.CTkComboBox(config_frame, width=400, state="readonly", values=list(self.presets.keys()))
        self.preset_combo.set(list(self.presets.keys())[0])
        self.preset_combo.pack(pady=10)
        
        ctk.CTkButton(config_frame, text="SEND WEIGHTS TO ARDUINO", command=self.send_preset_weights, fg_color="#FF8C00", hover_color="#CC7000").pack(pady=15)

        # --- Input Simulation Frame ---
        sim_frame = ctk.CTkFrame(self)
        sim_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(sim_frame, text="Simulate Switch Inputs", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(10, 15))
        
        sim_btn_frame = ctk.CTkFrame(sim_frame, fg_color="transparent")
        sim_btn_frame.pack(pady=10)
        
        # Define states and texts
        states = [(0, 0), (0, 1), (1, 0), (1, 1)]
        texts = ["S1:OFF, S2:OFF", "S1:OFF, S2:ON", "S1:ON, S2:OFF", "S1:ON, S2:ON"]
        
        # Create buttons and bind them to the command function
        for i, (s1, s2) in enumerate(states):
            cmd = f"I,{s1},{s2}"
            # Use lambda to pass the command string to send_command
            btn = ctk.CTkButton(sim_btn_frame, 
                                text=texts[i],
                                command=lambda c=cmd: self.send_command(c),
                                width=130) 
            btn.grid(row=0, column=i, padx=5)

        # --- Log Frame ---
        log_frame = ctk.CTkFrame(self)
        log_frame.pack(fill="both", expand=True, padx=20, pady=(10, 20))
        
        ctk.CTkLabel(log_frame, text="Arduino Monitor Log (Real-time Status)", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10, padx=10, anchor="w")
        
        self.log_text = ctk.CTkTextbox(log_frame, height=200, activate_scrollbars=True)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))


    # --- Serial Communication Methods ---

    def list_ports(self):
        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]
        
        if port_list:
            self.port_combo.configure(values=port_list)
            self.port_combo.set(port_list[0])
        else:
            self.port_combo.configure(values=["No Ports Found"])
            self.port_combo.set("No Ports Found")

    def toggle_connection(self):
        if not self.connected:
            port = self.port_combo.get()
            if not port or port == "No Ports Found":
                messagebox.showerror("Connection Error", "Please select a valid port.")
                return
            
            try:
                # IMPORTANT: Open the port
                self.ser = serial.Serial(port, 9600, timeout=1)
                time.sleep(2) # Give Arduino time to reset
                                
                self.connected = True
                self.running = True
                self.connect_btn.configure(text="Disconnect", fg_color="red", hover_color="#8B0000")
                self.status_label.configure(text="Status: Connected", text_color="green")
                                
                # Start reading thread
                self.reading_thread = threading.Thread(target=self.read_serial, daemon=True)
                self.reading_thread.start()
                self.log(f"Connected to {port} @ 9600 Baud.")
            except Exception as e:
                messagebox.showerror("Connection Error", f"Could not connect: {e}")
        else:
            self.disconnect()

    def disconnect(self):
        self.running = False
        if self.ser:
            self.ser.close()
        self.connected = False
        self.connect_btn.configure(text="Connect", fg_color="green", hover_color="#006400")
        self.status_label.configure(text="Status: Disconnected", text_color="red")
        self.log("Disconnected.")

    def read_serial(self):
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8').strip()
                    # Filter for status/feedback messages
                    if line.startswith("S_Inputs:") or line.startswith("SUCCESS:"):
                        self.after(0, lambda: self.log(f"Arduino: {line}"))
                    elif line.startswith("---"): # Catch startup message
                        self.after(0, lambda: self.log(f"Arduino: {line}"))
            except Exception as e:
                self.after(0, lambda: self.log(f"Read error: {e}"))
                self.after(0, self.disconnect) 
                break
            time.sleep(0.01)

    def send_command(self, cmd):
        if self.ser and self.connected:
            try:
                # CRITICAL: Send command followed by newline character
                self.ser.write((cmd + '\n').encode()) 
                
                # Log command if it's not a frequent input simulation
                if not cmd.startswith("I,"):
                    self.log(f"Sent command: {cmd}")
                
            except Exception as e:
                self.log(f"Send error: {e}")
                self.disconnect()
        else:
            messagebox.showwarning("Not Connected", "Please connect to the Arduino first.")

    def send_preset_weights(self):
        selected_key = self.preset_combo.get()
        command = self.presets.get(selected_key)
        
        if command:
            self.send_command(command)
        else:
            messagebox.showerror("Error", "Selected preset logic not recognized.")

    def log(self, message):
        timestamp = time.strftime("[%H:%M:%S]")
        self.log_text.insert("end", f"{timestamp} {message}\n")
        self.log_text.see("end")

    def on_closing(self):
        self.disconnect()
        self.destroy()

if __name__ == "__main__":
    app = ConfigToolGUI()
    app.mainloop()