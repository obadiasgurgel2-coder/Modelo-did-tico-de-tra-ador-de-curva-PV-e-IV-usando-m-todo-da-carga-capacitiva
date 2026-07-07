import os
import matplotlib.pyplot as plt

# --- CONFIGURAÇÃO ---
# Nome do arquivo onde você colou ou salvou os dados do Monitor Serial
NOME_ARQUIVO_CSV = "dados_painel.csv"


def carregar_dados_csv(caminho_arquivo):
    lista_v = []
    lista_i = []
    lista_p = []

    if not os.path.exists(caminho_arquivo):
        print(f"Erro: O arquivo '{caminho_arquivo}' não foi encontrado!")
        print("Certifique-se de criar o arquivo na mesma pasta deste script.")
        return None, None, None

    print(f"Lendo dados de: {caminho_arquivo}...")

    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        for num_linha, linha in enumerate(arquivo, 1):
            linha_limpa = linha.strip()

            # Ignora linhas vazias ou marcadores de texto do Arduino
            if not linha_limpa or "START" in linha_limpa or "END" in linha_limpa or ">" in linha_limpa:
                continue

            try:
                # O formato esperado gerado pelo Arduino é: Tensao,Corrente,Potencia
                partes = linha_limpa.split(",")

                # Garante que a linha possui pelo menos Tensão e Corrente
                if len(partes) >= 2:
                    v_val = float(partes[0])
                    i_val = float(partes[1])

                    # Se o Arduino já enviou a potência calculada, usa ela.
                    # Caso contrário, calcula em tempo de execução.
                    if len(partes) >= 3:
                        p_val = float(partes[2])
                    else:
                        p_val = v_val * i_val

                    lista_v.append(v_val)
                    lista_i.append(i_val)
                    lista_p.append(p_val)

            except ValueError:
                # Ignora linhas corrompidas ou cabeçalhos textuais sem quebrar o programa
                print(f"Aviso: Linha {num_linha} ignorada (formato inválido): '{linha_limpa}'")
                continue

    return lista_v, lista_i, lista_p


def plotar_curvas_solares(v, i, p):
    if not v or not i or not p:
        print("Erro: Nenhum dado válido foi processado para gerar os gráficos.")
        return

    # Cálculos de parâmetros importantes para exibição automática no terminal
    p_max = max(p)
    idx_mpp = p.index(p_max)
    v_mpp = v[idx_mpp]
    i_mpp = i[idx_mpp]
    v_oc = max(v)
    i_sc = max(i)

    print("\n========= Parâmetros Identificados =========")
    print(f" Tensão de Circuito Aberto (Voc) estimada: {v_oc:.2f} V")
    print(f" Corrente de Curto-Circuito (Isc) estimada: {i_sc:.2f} A")
    print(f" Potência Máxima (Pmax - MPP): {p_max:.2f} W")
    print(f" Ponto de Máxima Potência (MPP): Vmpp = {v_mpp:.2f} V | Impp = {i_mpp:.2f} A")
    print("============================================\n")

    # Configuração da janela com dois gráficos (Subplots) lado a lado
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    # --- Gráfico 1: Curva Característica I-V ---
    ax1.plot(v, i, color='blue', linestyle='-', linewidth=2.5, label='Curva I-V')
    # Destaca o ponto de máxima potência (MPP) no gráfico
    ax1.plot(v_mpp, i_mpp, marker='o', color='red', markersize=8,
             label=f'MPP ({v_mpp:.1f}V, {i_mpp:.1f}A)')

    ax1.set_title('Curva Característica I-V', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Tensão (V)', fontsize=10)
    ax1.set_ylabel('Corrente (A)', fontsize=10)
    ax1.grid(True, linestyle='--', alpha=0.6)
    ax1.legend(loc='best')
    ax1.set_xlim(left=0)
    ax1.set_ylim(bottom=0)

    # --- Gráfico 2: Curva de Potência P-V ---
    ax2.plot(v, p, color='darkorange', linestyle='-', linewidth=2.5, label='Curva P-V')
    # Destaca o topo da curva de potência (Pmax)
    ax2.plot(v_mpp, p_max, marker='o', color='red', markersize=8,
             label=f'Pmax ({p_max:.1f}W)')

    ax2.set_title('Curva de Potência P-V', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Tensão (V)', fontsize=10)
    ax2.set_ylabel('Potência (W)', fontsize=10)
    ax2.grid(True, linestyle='--', alpha=0.6)
    ax2.legend(loc='best')
    ax2.set_xlim(left=0)
    ax2.set_ylim(bottom=0)

    # Ajusta o espaçamento interno e exibe as curvas
    plt.tight_layout()
    plt.show()


if __name__ == '__main__':
    # Executa o fluxo de leitura e plotagem
    tensoes, correntes, potencias = carregar_dados_csv(NOME_ARQUIVO_CSV)
    plotar_curvas_solares(tensoes, correntes, potencias)