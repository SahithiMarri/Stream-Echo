import socket
import pyaudio
import pickle
import struct
import threading
import tkinter as tk
from tkinter import messagebox
import numpy as np
import wave
import os

# Audio and network config
host_ip = '127.0.0.1'
port = 5000
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

class AudioClient:
    def __init__(self):
        self.client_socket = None
        self.stream = None
        self.p = None
        self.running = False
        self.volume = 1.0
        self.muted = False

        self.record_frames = []
        self.recording_file = "recorded_audio.wav"

    def start_stream(self):
        try:
            self.p = pyaudio.PyAudio()
            self.stream = self.p.open(format=FORMAT,
                                      channels=CHANNELS,
                                      rate=RATE,
                                      input=True,
                                      frames_per_buffer=CHUNK)

            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((host_ip, port))

            self.running = True
            threading.Thread(target=self.send_data, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def send_data(self):
        while self.running:
            try:
                data = self.stream.read(CHUNK, exception_on_overflow=False)
                np_data = np.frombuffer(data, dtype=np.int16)

                # Apply volume or mute
                if self.muted:
                    np_data *= 0
                else:
                    np_data = np.clip(np_data * self.volume, -32768, 32767).astype(np.int16)

                self.update_waveform(np_data)
                byte_data = np_data.tobytes()

                # Send to server
                packed_data = pickle.dumps(byte_data)
                message_size = struct.pack("Q", len(packed_data))
                self.client_socket.sendall(message_size + packed_data)

                # Save for recording
                self.record_frames.append(byte_data)

            except Exception as e:
                print("Streaming Error:", e)
                break

    def stop_stream(self):
        self.running = False
        try:
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
            if self.p:
                self.p.terminate()
            if self.client_socket:
                self.client_socket.close()
        except:
            pass

        self.save_recording()

    def save_recording(self):
        if self.record_frames:
            wf = wave.open(self.recording_file, 'wb')
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(self.p.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b''.join(self.record_frames))
            wf.close()
            print(f"[✔] Audio saved to {self.recording_file}")
            messagebox.showinfo("Recording Saved", f"Saved as {os.path.abspath(self.recording_file)}")
            self.record_frames = []

    def update_waveform(self, np_data):
        canvas.delete("waveform")
        height = 100
        scale = height / 32768
        for x in range(0, len(np_data) - 1, 2):
            y1 = height//2 - int(np_data[x] * scale)
            y2 = height//2 - int(np_data[x + 1] * scale)
            canvas.create_line(x//2, y1, x//2 + 1, y2, fill='cyan', tags="waveform")

    def set_volume(self, val):
        self.volume = float(val)

    def toggle_mute(self):
        self.muted = not self.muted
        mute_button.config(text="Unmute" if self.muted else "Mute")

# GUI setup
client = AudioClient()
root = tk.Tk()
root.title("Audio Streaming Client")
root.geometry("360x330")
root.resizable(False, False)

tk.Label(root, text="Audio Streaming Client", font=("Arial", 14)).pack(pady=10)
status_label = tk.Label(root, text="Status: Stopped", fg="red", font=("Arial", 12))
status_label.pack()

# Start/Stop buttons
tk.Button(root, text="Start", width=12, bg="green", fg="white",
          command=lambda: [client.start_stream(), status_label.config(text="Status: Streaming", fg="green")]).pack(pady=5)

tk.Button(root, text="Stop", width=12, bg="red", fg="white",
          command=lambda: [client.stop_stream(), status_label.config(text="Status: Stopped", fg="red")]).pack(pady=5)

# Mute/Unmute
mute_button = tk.Button(root, text="Mute", width=12, command=client.toggle_mute)
mute_button.pack(pady=5)

# Volume Slider
tk.Label(root, text="Volume").pack()
volume_slider = tk.Scale(root, from_=0, to=2, resolution=0.1, orient=tk.HORIZONTAL, command=client.set_volume)
volume_slider.set(1.0)
volume_slider.pack()

# Waveform canvas
canvas = tk.Canvas(root, width=CHUNK//2, height=100, bg="black")
canvas.pack(pady=10)

root.protocol("WM_DELETE_WINDOW", lambda: [client.stop_stream(), root.destroy()])
root.mainloop()
