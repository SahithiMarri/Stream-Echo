import socket
import pyaudio
import pickle
import struct

# Server settings
host_ip = '127.0.0.1' # Replace with your server's IP
port = 5000

# Initialize PyAudio
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=44100,
                input=True,
                frames_per_buffer=1024)

# Create socket
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client_socket.connect((host_ip, port))

while True:
    data = stream.read(1024)
    message = pickle.dumps(data)
    message_size = struct.pack("Q", len(message))
    client_socket.sendall(message_size + message)

client_socket.close() 
