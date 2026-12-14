
import json
import platform
import socket
import struct
from datetime import datetime

import psutil

HOST = "0.0.0.0"
PORTA = 5000


# Recebe exatamente a quantidade de bytes solicitada
def receber_exatamente(conexao, quantidade):
    dados = bytearray()

    while len(dados) < quantidade:
        bloco = conexao.recv(quantidade - len(dados))

        if not bloco:
            raise ConnectionError("Conexao encerrada.")

        dados.extend(bloco)

    return bytes(dados)


# Recebe uma mensagem JSON utilizando framing
def receber_json(conexao):
    cabecalho = receber_exatamente(conexao, 4)
    tamanho = struct.unpack("!I", cabecalho)[0]

    conteudo = receber_exatamente(conexao, tamanho)

    return json.loads(conteudo.decode("utf-8"))


# Envia uma mensagem JSON utilizando framing
def enviar_json(conexao, objeto):
    conteudo = json.dumps(
        objeto, ensure_ascii=False
    ).encode("utf-8")

    cabecalho = struct.pack("!I", len(conteudo))

    conexao.sendall(cabecalho + conteudo)


# 1. Informacoes das CPUs
def obter_cpus():
    frequencia = psutil.cpu_freq()

    return {
        "nucleos_fisicos": psutil.cpu_count(logical=False),
        "nucleos_logicos": psutil.cpu_count(logical=True),
        "uso_total_percentual": psutil.cpu_percent(interval=1),
        "uso_por_nucleo": psutil.cpu_percent(
            interval=0.1, percpu=True
        ),
        "frequencia_mhz": (
            frequencia.current if frequencia else None
        )
    }


# 2. Memoria RAM e virtual
def obter_memoria():
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "ram": {
            "total_bytes": ram.total,
            "disponivel_bytes": ram.available,
            "usada_bytes": ram.used,
            "percentual_usado": ram.percent
        },
        "memoria_virtual": {
            "total_bytes": swap.total,
            "usada_bytes": swap.used,
            "livre_bytes": swap.free,
            "percentual_usado": swap.percent
        }
    }


# 3. Informacoes dos discos
def obter_discos():
    particoes = []

    for particao in psutil.disk_partitions(all=False):
        try:
            uso = psutil.disk_usage(particao.mountpoint)

            particoes.append({
                "dispositivo": particao.device,
                "ponto_montagem": particao.mountpoint,
                "sistema_arquivos": particao.fstype,
                "total_bytes": uso.total,
                "usado_bytes": uso.used,
                "livre_bytes": uso.free,
                "percentual_usado": uso.percent
            })

        except (PermissionError, OSError):
            continue

    return {"particoes": particoes}


# 4. Lista de processos
def obter_processos():
    processos = []

    for processo in psutil.process_iter(
        ["pid", "name", "username", "status", "memory_percent"]
    ):
        try:
            info = processo.info

            processos.append({
                "pid": info["pid"],
                "nome": info["name"],
                "usuario": info["username"],
                "status": info["status"],
                "memoria_percentual": round(
                    info["memory_percent"] or 0, 2
                )
            })

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    return {
        "quantidade": len(processos),
        "processos": processos
    }


# 5. Cinco processos com maior uso de CPU
def obter_top5_cpu():
    processos = list(psutil.process_iter())

    # Inicializa os contadores de CPU
    for processo in processos:
        try:
            processo.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    psutil.cpu_percent(interval=0.5)

    ranking = []

    for processo in processos:
        try:
            ranking.append({
                "pid": processo.pid,
                "nome": processo.name(),
                "cpu_percentual": processo.cpu_percent(
                    interval=None
                ),
                "memoria_percentual": round(
                    processo.memory_percent(), 2
                )
            })

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    ranking.sort(
        key=lambda processo: processo["cpu_percentual"],
        reverse=True
    )

    return {"top_5": ranking[:5]}


# 6. Informacoes de rede
def obter_redes():
    enderecos = psutil.net_if_addrs()
    estatisticas = psutil.net_if_stats()

    interfaces = {}

    for nome, lista in enderecos.items():
        interfaces[nome] = {
            "enderecos": [
                {
                    "familia": str(endereco.family),
                    "endereco": endereco.address,
                    "mascara": endereco.netmask
                }
                for endereco in lista
            ],
            "ativa": (
                estatisticas[nome].isup
                if nome in estatisticas else None
            ),
            "velocidade_mbps": (
                estatisticas[nome].speed
                if nome in estatisticas else None
            )
        }

    trafego = psutil.net_io_counters(pernic=True)

    bytes_rede = {
        nome: {
            "bytes_enviados": contador.bytes_sent,
            "bytes_recebidos": contador.bytes_recv,
            "pacotes_enviados": contador.packets_sent,
            "pacotes_recebidos": contador.packets_recv
        }
        for nome, contador in trafego.items()
    }

    return {
        "interfaces": interfaces,
        "trafego": bytes_rede
    }


# 7. Opcional: informacoes gerais do sistema
def obter_sistema():
    return {
        "sistema_operacional": platform.system(),
        "versao": platform.version(),
        "arquitetura": platform.machine(),
        "tempo_ligado_segundos": int(
            datetime.now().timestamp() - psutil.boot_time()
        ),
        "usuarios_conectados": [
            {
                "usuario": usuario.name,
                "terminal": usuario.terminal
            }
            for usuario in psutil.users()
        ]
    }


# Associa cada opcao a sua respectiva funcao
ACOES = {
    "1": obter_cpus,
    "2": obter_memoria,
    "3": obter_discos,
    "4": obter_processos,
    "5": obter_top5_cpu,
    "6": obter_redes,
    "7": obter_sistema
}


# Processa a solicitacao recebida do cliente
def processar_requisicao(requisicao):
    if not isinstance(requisicao, dict):
        return {
            "sucesso": False,
            "erro": "Requisicao invalida."
        }

    opcao = str(requisicao.get("opcao", ""))

    if opcao == "8":
        return {
            "sucesso": True,
            "mensagem": "Cliente solicitou encerramento.",
            "encerrar": True
        }

    funcao = ACOES.get(opcao)

    if funcao is None:
        return {
            "sucesso": False,
            "erro": "Opcao invalida."
        }

    try:
        return {
            "sucesso": True,
            "opcao": opcao,
            "dados": funcao()
        }

    except Exception as erro:
        return {
            "sucesso": False,
            "erro": str(erro)
        }


# Atende um cliente
def atender_cliente(conexao, endereco):
    print(f"Cliente conectado: {endereco}")

    try:
        while True:
            requisicao = receber_json(conexao)

            resposta = processar_requisicao(requisicao)

            enviar_json(conexao, resposta)

            if resposta.get("encerrar"):
                break

    except (
        ConnectionError,
        OSError,
        json.JSONDecodeError,
        struct.error
    ) as erro:
        print(f"Erro na comunicacao: {erro}")

    finally:
        conexao.close()
        print(f"Cliente desconectado: {endereco}")


# Inicializa o servidor TCP
def iniciar_servidor():
    with socket.socket(
        socket.AF_INET, socket.SOCK_STREAM
    ) as servidor:

        servidor.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        servidor.bind((HOST, PORTA))
        servidor.listen(5)

        print(
            f"Servidor aguardando conexoes em {HOST}:{PORTA}..."
        )

        while True:
            conexao, endereco = servidor.accept()

            atender_cliente(conexao, endereco)


if __name__ == "__main__":
    try:
        iniciar_servidor()

    except KeyboardInterrupt:
        print("\nServidor encerrado.")
