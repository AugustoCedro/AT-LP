
import json
import socket
import struct

HOST = "192.168.0.9"
PORTA = 5000


# Recebe exatamente a quantidade de bytes solicitada
def receber_exatamente(conexao, quantidade):
    dados = bytearray()

    while len(dados) < quantidade:
        bloco = conexao.recv(quantidade - len(dados))

        if not bloco:
            raise ConnectionError("Servidor encerrou a conexao.")

        dados.extend(bloco)

    return bytes(dados)


# Envia uma mensagem JSON utilizando framing
def enviar_json(conexao, objeto):
    conteudo = json.dumps(
        objeto, ensure_ascii=False
    ).encode("utf-8")

    cabecalho = struct.pack("!I", len(conteudo))

    conexao.sendall(cabecalho + conteudo)


# Recebe uma mensagem JSON utilizando framing
def receber_json(conexao):
    cabecalho = receber_exatamente(conexao, 4)

    tamanho = struct.unpack("!I", cabecalho)[0]

    conteudo = receber_exatamente(conexao, tamanho)

    return json.loads(conteudo.decode("utf-8"))


# Exibe o menu de opcoes
def exibir_menu():
    print("\n========== MONITORAMENTO DO SISTEMA ==========")
    print("1. CPUs")
    print("2. Memoria RAM e virtual")
    print("3. Discos")
    print("4. Processos")
    print("5. Processos Top 5 CPU")
    print("6. Redes")
    print("7. Informacoes gerais do sistema")
    print("8. Sair")
    print("===============================================")


# Exibe os dados recebidos do servidor
def exibir_dados(dados, nivel=0):
    recuo = "  " * nivel

    if isinstance(dados, dict):
        for chave, valor in dados.items():
            print(
                f"{recuo}{chave.replace('_', ' ').capitalize()}:"
            )
            exibir_dados(valor, nivel + 1)

    elif isinstance(dados, list):
        if not dados:
            print(f"{recuo}(nenhum dado)")

        for item in dados:
            if isinstance(item, (dict, list)):
                print(f"{recuo}-")
                exibir_dados(item, nivel + 1)
            else:
                print(f"{recuo}- {item}")

    else:
        print(f"{recuo}{dados}")


# Executa o cliente
def executar_cliente():
    print(f"Conectando a {HOST}:{PORTA}...")

    try:
        with socket.socket(
            socket.AF_INET, socket.SOCK_STREAM
        ) as cliente:

            cliente.connect((HOST, PORTA))

            print("Conectado ao servidor!")

            while True:
                exibir_menu()

                opcao = input("Escolha uma opcao: ").strip()

                if opcao not in {
                    "1", "2", "3", "4",
                    "5", "6", "7", "8"
                }:
                    print("Opcao invalida. Digite de 1 a 8.")
                    continue

                # Envia a opcao para o servidor
                enviar_json(cliente, {"opcao": opcao})

                # Recebe a resposta do servidor
                resposta = receber_json(cliente)

                if opcao == "8":
                    print(
                        resposta.get(
                            "mensagem",
                            "Conexao encerrada."
                        )
                    )
                    break

                if resposta.get("sucesso"):
                    print("\n------ INFORMACOES RECEBIDAS ------")

                    exibir_dados(
                        resposta.get("dados", {})
                    )

                    print("-----------------------------------")

                else:
                    print("Erro:", resposta.get("erro"))

    except ConnectionRefusedError:
        print(
            "Conexao recusada. Verifique se o servidor esta ligado."
        )

    except (
        OSError,
        ConnectionError,
        json.JSONDecodeError,
        struct.error
    ) as erro:
        print(f"Erro na comunicacao: {erro}")


if __name__ == "__main__":
    executar_cliente()
