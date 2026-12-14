
import socket
import ipaddress
import threading
import multiprocessing
import time
import errno


# ==========================================================
# CONFIGURAÇÕES GERAIS
# Base: Aula 51 - Sockets
# ==========================================================

PORTAS = [20, 21, 22, 23, 25, 56, 80, 110, 443]

NOMES_PORTAS = {
    20: "FTP",
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    56: "DNS (porta do enunciado)",
    80: "HTTP",
    110: "POP3",
    443: "HTTPS"
}

TIMEOUT = 0.25


# ==========================================================
# FUNÇÃO PRINCIPAL DE VERIFICAÇÃO
# Base: Aula 51 - Sockets
# ==========================================================

def verificar_porta(ip, porta):

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:

        # Evita que uma tentativa demore indefinidamente
        sock.settimeout(TIMEOUT)

        # Tenta estabelecer uma conexão TCP
        resultado = sock.connect_ex((ip, porta))

        if resultado == 0:
            return "aberta"

        # Uma conexão recusada também indica que o host respondeu
        if resultado == errno.ECONNREFUSED:
            return "fechada"

        return "sem_resposta"


def scan_host(ip):

    ativo = False
    portas_abertas = []

    for porta in PORTAS:

        resultado = verificar_porta(ip, porta)

        if resultado in ("aberta", "fechada"):
            ativo = True

        if resultado == "aberta":
            portas_abertas.append(porta)

    if ativo:
        return (ip, portas_abertas)

    return None


# ==========================================================
# FUNÇÃO PARA EXIBIR OS RESULTADOS
# ==========================================================

def exibir_resultados(resultados, tempo):

    encontrados = [r for r in resultados if r is not None]

    encontrados.sort(key=lambda r: ipaddress.ip_address(r[0]))

    for ip, portas in encontrados:

        if portas:
            descricao = ", ".join(
                f"{porta} ({NOMES_PORTAS[porta]})"
                for porta in portas
            )
        else:
            descricao = "Nenhuma das portas testadas está aberta"

        print(f"Host: {ip} | Portas abertas: {descricao}")

    print(f"Tempo total: {tempo:.2f} segundos")
    print(f"Hosts ativos encontrados: {len(encontrados)}")


# ==========================================================
# VERSÃO 1 - MONOTHREAD
# ==========================================================

def scanner_monothread(ips):

    inicio = time.perf_counter()

    resultados = []

    # Verifica cada host sequencialmente
    for ip in ips:

        resultado = scan_host(ip)

        if resultado is not None:
            resultados.append(resultado)

    fim = time.perf_counter()

    return resultados, fim - inicio


# ==========================================================
# VERSÃO 2 - MULTITHREAD
# Base: exemplo tcp_multithread_server.py
# ==========================================================

def tarefa_thread(lista_ips, resultados, lock):

    for ip in lista_ips:

        resultado = scan_host(ip)

        if resultado is not None:

            # Evita que duas threads alterem a lista ao mesmo tempo
            with lock:
                resultados.append(resultado)


def scanner_multithread(ips):

    inicio = time.perf_counter()

    resultados = []
    lock = threading.Lock()

    quantidade_threads = min(50, len(ips))

    threads = []

    # Divide os IPs entre as threads
    for i in range(quantidade_threads):

        lista = ips[i::quantidade_threads]

        thread = threading.Thread(
            target=tarefa_thread,
            args=(lista, resultados, lock)
        )

        threads.append(thread)
        thread.start()

    # Aguarda todas as threads terminarem
    for thread in threads:
        thread.join()

    fim = time.perf_counter()

    return resultados, fim - inicio


# ==========================================================
# VERSÃO 3 - MULTIPROCESSOS
# Utiliza multiprocessing.Pool
# ==========================================================

def scanner_multiprocessos(ips):

    inicio = time.perf_counter()

    quantidade_processos = min(
        multiprocessing.cpu_count(),
        8
    )

    # Distribui os hosts entre os processos
    with multiprocessing.Pool(
        processes=quantidade_processos
    ) as pool:

        resultados = pool.map(scan_host, ips)

    fim = time.perf_counter()

    return resultados, fim - inicio


# ==========================================================
# EXECUÇÃO PRINCIPAL
# ==========================================================

if __name__ == "__main__":

    subrede = input(
        "Digite a sub-rede para verificar (ex: 10.2.12.0/24): "
    )

    try:

        rede = ipaddress.ip_network(subrede, strict=False)

        if rede.version != 4:
            raise ValueError("Informe uma sub-rede IPv4.")

        ips = [str(ip) for ip in rede.hosts()]

    except ValueError as erro:

        print("Sub-rede inválida:", erro)
        exit()

    print(f"\nSub-rede: {rede}")
    print(f"Quantidade de hosts: {len(ips)}")

    # VERSÃO 1
    print("\n========== MONOTHREAD ==========")

    resultados, tempo = scanner_monothread(ips)
    exibir_resultados(resultados, tempo)

    # VERSÃO 2
    print("\n========== MULTITHREAD ==========")

    resultados, tempo = scanner_multithread(ips)
    exibir_resultados(resultados, tempo)

    # VERSÃO 3
    print("\n========== MULTIPROCESSOS ==========")

    resultados, tempo = scanner_multiprocessos(ips)
    exibir_resultados(resultados, tempo)
