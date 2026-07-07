import serial
import time
import matplotlib.pyplot as plt
import numpy as np

# --- CONFIGURAÇÕES DA PORTA SERIAL ---
# IMPORTANTE: Altere 'COM3' para a porta correta do seu Arduino Mega no Windows
PORTA_SERIAL = 'COM3'
BAUD_RATE = 115200


def ler_curva_serial():
    lista_v = []
    lista_i = []
    lista_p = []

    try:
        # Inicializa a comunicação com o Arduino Mega
        print(f"Conectando à porta {PORTA_SERIAL}...")
        arduino = serial.Serial(PORTA_SERIAL, BAUD_RATE, timeout=3)
        time.sleep(2)  # Aguarda o reset automático de inicialização do Arduino

        # Limpa o buffer de entrada de mensagens residuais
        arduino.reset_input_buffer()

        print("Enviando comando 'G' para disparar o chaveamento...")
        arduino.write(b'G')

        em_captura = False

        while True:
            # Lê a linha enviada pelo monitor serial
            linha = arduino.readline().decode('utf-8', errors='ignore').strip()

            if not linha:
                continue

            # Identifica o início do bloco de dados de alta velocidade
            if "START_DATA" in linha:
                em_captura = True
                print("Recebendo dados calculados pelo Arduino...")
                continue

            # Identifica o fim do bloco de dados
            if "END_DATA" in linha:
                print("Todos os pontos foram recebidos com sucesso!")
                break

            # Processa os valores numéricos separados por vírgula
            if em_captura:
                try:
                    # Formato esperado: Tensao,Corrente,Potencia
                    valores = linha.split(',')
                    if len(valores) >= 3:
                        v = float(valores[0])
                        i = float(valores[1])
                        p = float(valores[2])

                        lista_v.append(v)
                        lista_i.append(i)
                        lista_p.append(p)
                except ValueError:
                    # Ignora linhas corrompidas por ruído de comunicação
                    continue

        arduino.close()
        return lista_v, lista_i, lista_p

    except Exception as e:
        print(f"Erro ao comunicar com o Arduino: {e}")
        return None, None, None


def processar_e_plotar_curvas(v_raw, i_raw, p_raw):
    if not v_raw or not i_raw or not p_raw:
        print("Erro: Não há dados válidos para gerar os gráficos.")
        return

    v_arr = np.array(v_raw)
    i_arr = np.array(i_raw)
    p_arr = np.array(p_raw)

    # Encontrar os parâmetros globais baseados nos pontos reais
    v_oc = np.max(v_arr)
    i_sc = np.max(i_arr)
    idx_mpp_real = np.argmax(p_arr)
    v_mpp_real = v_arr[idx_mpp_real]
    i_mpp_real = i_arr[idx_mpp_real]
    p_max_real = p_arr[idx_mpp_real]

    # --- DIVISÃO DOS DADOS EM DOIS GRUPOS (Limiar em 14V) ---
    LIMIAR_V = 14.0

    # Grupo 1: 0V até 14V (Zona de alta corrente estável)
    mask_g1 = v_arr <= LIMIAR_V
    v_g1 = v_arr[mask_g1]
    i_g1 = i_arr[mask_g1]

    # Grupo 2: Acima de 14V (Zona do joelho, MPP e circuito aberto)
    mask_g2 = v_arr > LIMIAR_V
    v_g2 = v_arr[mask_g2]
    i_g2 = i_arr[mask_g2]

    # --- PROCESSAMENTO DO GRUPO 1: Ordenação por Tensão Crescente ---
    if len(v_g1) > 0:
        idx_sort_g1 = np.argsort(v_g1)
        v_g1_processado = v_g1[idx_sort_g1]
        i_g1_processado = i_g1[idx_sort_g1]
    else:
        v_g1_processado = np.array([])
        i_g1_processado = np.array([])

    # --- PROCESSAMENTO DO GRUPO 2: Ordenação por Corrente Decrescente ---
    if len(v_g2) > 0:
        # Ordena do maior I para o menor I para caminhar corretamente em direção à Voc
        idx_sort_g2 = np.argsort(i_g2)[::-1]
        v_g2_processado = v_g2[idx_sort_g2]
        i_g2_processado = i_g2[idx_sort_g2]
    else:
        v_g2_processado = np.array([])
        i_g2_processado = np.array([])

    # --- CONCATENAÇÃO DAS DUAS TRAJETÓRIAS ---
    v_ajustado = np.concatenate((v_g1_processado, v_g2_processado))
    i_ajustado = np.concatenate((i_g1_processado, i_g2_processado))
    p_ajustado = v_ajustado * i_ajustado

    print("\n========= RESULTADOS DO ENSAIO HÍBRIDO =========")
    print(f"Tensão de Circuito Aberto (Voc): {v_oc:.2f} V")
    print(f"Corrente de Curto-Circuito (Isc): {i_sc:.2f} A")
    print(f"Potência Máxima Real Coletada (Pmax): {p_max_real:.2f} W")
    print(f"Ponto de Máxima Potência (MPP): {v_mpp_real:.2f}V @ {i_mpp_real:.2f}A")
    print("===================================================\n")

    # =================================================================
    # FIGURA 1: APENAS PONTOS DISCRETOS (Dados Brutos)
    # =================================================================
    fig1, (ax1_p, ax2_p) = plt.subplots(1, 2, figsize=(14, 5))
    fig1.canvas.manager.set_window_title('Figura 1 - Dados Brutos Coletados (Pontos)')

    # 1. Gráfico Curva I-V (Pontos)
    ax1_p.plot(v_arr, i_arr, 'o', color='royalblue', markersize=3, label='Pontos Coletados')
    ax1_p.plot(v_mpp_real, i_mpp_real, 'ro', markersize=8, label=f'MPP Real ({v_mpp_real:.1f}V, {i_mpp_real:.1f}A)')
    ax1_p.set_title('Curva Característica I-V (Pontos)', fontsize=12, fontweight='bold')
    ax1_p.set_xlabel('Tensão do Painel (V)')
    ax1_p.set_ylabel('Corrente do Painel (A)')
    ax1_p.grid(True, linestyle='--', alpha=0.5)
    ax1_p.set_xlim(left=0, right=v_oc + 1)
    ax1_p.set_ylim(bottom=0, top=i_sc + 0.5)
    ax1_p.legend()

    # 2. Gráfico Curva P-V (Pontos)
    ax2_p.plot(v_arr, p_arr, 'o', color='salmon', markersize=3, label='Pontos de Potência')
    ax2_p.plot(v_mpp_real, p_max_real, 'go', markersize=8, label=f'Pmax ({p_max_real:.1f}W)')
    ax2_p.set_title('Curva de Potência P-V (Pontos)', fontsize=12, fontweight='bold')
    ax2_p.set_xlabel('Tensão do Painel (V)')
    ax2_p.set_ylabel('Potência Calculada (W)')
    ax2_p.grid(True, linestyle='--', alpha=0.5)
    ax2_p.set_xlim(left=0, right=v_oc + 1)
    ax2_p.set_ylim(bottom=0, top=p_max_real + 5)
    ax2_p.legend()
    fig1.tight_layout()

    # =================================================================
    # FIGURA 2: LINHAS CONTÍNUAS (Trajetória Híbrida Ajustada)
    # =================================================================
    fig2, (ax1_l, ax2_l) = plt.subplots(1, 2, figsize=(14, 5))
    fig2.canvas.manager.set_window_title('Figura 2 - Curvas Ajustadas (Linhas)')

    # 1. Gráfico Curva I-V (Linhas)
    ax1_l.plot(v_ajustado, i_ajustado, '-', color='darkblue', linewidth=2.5, label='Curva I-V Acoplada')
    ax1_l.plot(v_mpp_real, i_mpp_real, 'ro', markersize=8, label=f'MPP Real ({v_mpp_real:.1f}V, {i_mpp_real:.1f}A)')
    ax1_l.set_title('Curva Característica I-V (Linha)', fontsize=12, fontweight='bold')
    ax1_l.set_xlabel('Tensão do Painel (V)')
    ax1_l.set_ylabel('Corrente do Painel (A)')
    ax1_l.grid(True, linestyle='--', alpha=0.5)
    ax1_l.set_xlim(left=0, right=v_oc + 1)
    ax1_l.set_ylim(bottom=0, top=i_sc + 0.5)
    ax1_l.legend()

    # 2. Gráfico Curva P-V (Linhas)
    ax2_l.plot(v_ajustado, p_ajustado, '-', color='darkred', linewidth=2.5, label='Curva P-V Acoplada')
    ax2_l.plot(v_mpp_real, p_max_real, 'go', markersize=8, label=f'Pmax ({p_max_real:.1f}W)')
    ax2_l.set_title('Curva de Potência P-V (Linha)', fontsize=12, fontweight='bold')
    ax2_l.set_xlabel('Tensão do Painel (V)')
    ax2_l.set_ylabel('Potência Calculada (W)')
    ax2_l.grid(True, linestyle='--', alpha=0.5)
    ax2_l.set_xlim(left=0, right=v_oc + 1)
    ax2_l.set_ylim(bottom=0, top=p_max_real + 5)
    ax2_l.legend()
    fig2.tight_layout()

    # Exibe as duas janelas de maneira independente na tela
    plt.show()


if __name__ == '__main__':
    # Garante que o monitor serial da IDE do Arduino esteja FECHADO antes de rodar!
    tensoes, correntes, potencias = ler_curva_serial()
    processar_e_plotar_curvas(tensoes, correntes, potencias)