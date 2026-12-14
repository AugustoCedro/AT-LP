# cliente_ssl.py
# O código exibe a cifra utilizada pelo servidor para estabelecer a conexão segura com o cliente, 
# garantindo a confidencialidade, integridade e autenticidade dos dados utilizando OpenSSL

import ssl, socket
from pathlib import Path

#HOST, PORTA = "example.com", 443
HOST, PORTA = "192.168.0.9", 4443 # Utilizado para o teste com o servidor TLS
CAMINHO_CERT = Path(__file__).parent / "cert.pem"

def exibir_cifra(secure_sock):
    cifra_atual = secure_sock.cipher()
    print("\n--- Detalhes da Cifra ---")
    print(f"Cifra negociada: {cifra_atual[0]}")
    print(f"Versão do protocolo: {cifra_atual[1]}")
    print(f"Tamanho da chave (bits): {cifra_atual[2]}")

def exibir_certificado(secure_sock):
    cert = secure_sock.getpeercert()
    # Converte as tuplas aninhadas de subject e issuer em dicionários simples
    titular = dict(item[0] for item in cert.get("subject", ()))
    emissor = dict(item[0] for item in cert.get("issuer", ()))
    #dominios_alt = [valor for tipo, valor in cert.get("subjectAltName", ()) if tipo == "DNS"]
    # Utilizado para o teste com o servidor TLS
    dominios_alt = [f"{tipo}: {valor}" for tipo, valor in cert.get("subjectAltName", ())]
    print("\n--- Detalhes do Certificado ---")
    print(f"Titular (Common Name): {titular.get('commonName')}")
    print(f"Organização: {titular.get('organizationName', 'Não informada')}")
    print(f"Emissor (CA): {emissor.get('commonName')} ({emissor.get('organizationName')})")
    print(f"Válido de: {cert.get('notBefore')}")
    print(f"Válido até: {cert.get('notAfter')}")
    print(f"Domínios cobertos (SAN): {', '.join(dominios_alt)}")

def enviar_requisicao(secure_sock):
    requisicao = (
        f"GET / HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n\r\n"
    )
    secure_sock.sendall(requisicao.encode("utf-8"))

def receber_resposta(secure_sock):
    # bytearray funciona como uma "lista mutável de bytes", permitindo usar o método .extend(dados) 
    # para ir acumulando os pedaços que chegam da rede de forma muito mais eficiente e limpa
    resposta = bytearray()
    while True:
        dados = secure_sock.recv(4096)
        if not dados:
            break
        resposta.extend(dados)
    return resposta

def exibir_resposta(resposta):
    print("\nResposta recebida do servidor:")
    print(resposta.decode("utf-8", errors="ignore"))

if __name__ == "__main__":
    try:
        print(f"Tentando estabelecer conexão segura com {HOST}:{PORTA} ...")
        # Cria o contexto SSL padrão com validação de certificados
        #contexto = ssl.create_default_context()
        # Aponta para o certificado autoassinado do servidor como fonte confiável
        contexto = ssl.create_default_context(cafile=str(CAMINHO_CERT))
        with socket.create_connection((HOST, PORTA), timeout=10) as sock:
            with contexto.wrap_socket(sock, server_hostname=HOST) as secure_sock:
                print("Conexão segura com o servidor estabelecida com sucesso!")
                exibir_cifra(secure_sock)
                exibir_certificado(secure_sock)
                enviar_requisicao(secure_sock)
                resposta = receber_resposta(secure_sock)
                exibir_resposta(resposta)
    except ssl.SSLCertVerificationError as ex:
        print(f"Erro de Verificação de Certificado: o certificado não é confiável - {ex}")
    except socket.gaierror as ex:
        print(f"Erro de DNS: não foi possível resolver o host '{HOST}' - {ex}")
    except socket.timeout as ex:
        print(f"Erro: timeout ({ex})")
    except ssl.SSLError as ex:
        print(f"Erro de Criptografia/SSL: falha no certificado ou no handshake - {ex}")
    except socket.error as ex:
        print(f"Erro de Socket/Conexão: {ex}")
    except Exception as ex:
        print(f"Erro inesperado: {ex}")            