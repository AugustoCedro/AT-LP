
from scapy.all import sniff, IP, TCP

PORTA = 5000
INTERFACE = "ens33"


def identificar_flags(tcp):
    flags = tcp.flags

    if flags == 0x02:
        return "SYN"
    elif flags == 0x12:
        return "SYN-ACK"
    elif flags == 0x10:
        return "ACK"

    return None


def analisar_pacote(pacote):
    if IP not in pacote or TCP not in pacote:
        return

    ip = pacote[IP]
    tcp = pacote[TCP]

    etapa = identificar_flags(tcp)

    if etapa is None:
        return

    print("\n========== PACOTE TCP ==========")
    print(f"Etapa: {etapa}")
    print(f"Origem: {ip.src}:{tcp.sport}")
    print(f"Destino: {ip.dst}:{tcp.dport}")
    print(f"Sequence Number: {tcp.seq}")
    print(f"Acknowledgment Number: {tcp.ack}")
    print(f"Window Size: {tcp.window}")

    mss = None

    for opcao, valor in tcp.options:
        if opcao == "MSS":
            mss = valor
            break

    if mss is not None:
        print(f"MSS anunciado: {mss} bytes")
    else:
        print("MSS: nao anunciado neste pacote")

    print("================================")


def iniciar_sniffer():
    print(f"Capturando trafego TCP na porta {PORTA}...")
    print("Aguardando o three-way handshake...\n")

    sniff(
        iface=INTERFACE,
        filter=f"tcp port {PORTA}",
        prn=analisar_pacote,
        store=False
    )


if __name__ == "__main__":
    try:
        iniciar_sniffer()
    except KeyboardInterrupt:
        print("\nCaptura encerrada.")
