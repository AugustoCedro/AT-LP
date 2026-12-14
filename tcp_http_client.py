# Cliente HTTP
import socket

SERVER_IP = "192.168.0.9"
SERVER_PORT = 5000

print(f"Conectando {SERVER_IP} na porta {SERVER_PORT} ...")
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.connect((SERVER_IP, SERVER_PORT))
    requisicao = f"GET / HTTP/1.1\r\nHost: {SERVER_IP}\r\nConnection: close\r\n\r\n"
    sock.sendall(requisicao.encode("utf-8"))
    reply = sock.recv(4096)
    print(f"Resposta do {SERVER_IP}:")
    print(reply.decode())