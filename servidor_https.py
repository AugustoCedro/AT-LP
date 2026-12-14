# servidor_https.py que será executado Ubuntu

from http.server import HTTPServer, BaseHTTPRequestHandler
import ssl

class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("Olá, turma! Conexão HTTPS estabelecida.".encode("utf-8"))

if __name__ == "__main__":
    HOST, PORTA = "0.0.0.0", 4443 # localhost gera erro
    https_server = HTTPServer((HOST, PORTA), SimpleHTTPRequestHandler)
    
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")  
    
    https_server.socket = context.wrap_socket(https_server.socket, server_side=True)
    print(f"Servidor HTTPS rodando em https://{HOST}:{PORTA} ...")
    print("Pressione Ctrl+C para encerrar o servidor")
    try:
        https_server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando o servidor HTTPS...")
    finally:
        https_server.server_close()
        print("Servidor encerrado com segurança.")