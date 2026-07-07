// ====================================================================
// DECLARAÇÕES GLOBAIS (Pinos, Calibrações e Hardware)
// ====================================================================
const int PIN_RELE = 2;     // Sinal que aciona o módulo Relé
const int PIN_SENS_I = A0;  // Entrada do Amplificador Operacional (uA741)
const int PIN_SENS_V = A1;  // Entrada do Divisor de Tensão

// Constantes de Calibração de Tensão
const float VREF = 5.0;                         // Tensão de operação do ADC (Mega)
const float DIVIDER_RATIO = (47.0 + 5.1) / 5.1; // Fator do seu divisor de tensão

// Constantes do Shunt + AmpOp (Ganho = 1 + 10k/2.2k = 5.54)
const float SHUNT_RESISTANCE = 0.1;  // Resistor shunt de 0.1 Ohm
const float OPA_GAIN = 5.54;         // Ganho atualizado do hardware

// Configurações da Janela de Amostragem
const int NUM_SAMPLES = 600;         // Quantidade de pontos coletados
uint16_t raw_v[NUM_SAMPLES];
uint16_t raw_i[NUM_SAMPLES];

// ====================================================================
// CONFIGURAÇÃO INICIAL (Setup)
// ====================================================================
void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW); // Garante início em descarga completa (NF)
  Serial.println(">>> Sistema Pronto (Shunt + uA741 - Ganho 5.54). Envie 'G' para iniciar. <<<");
}

// ====================================================================
// LAÇO PRINCIPAL (Loop)
// ====================================================================
void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    if (cmd == 'G' || cmd == 'g') {
      executarEnsaioRele();
    }
  }
}

// ====================================================================
// FUNÇÃO DE ENSAIO PRINCIPAL (Otimizada para Proteus & 4700uF)
// ====================================================================
void executarEnsaioRele() {
  // 1. Assegura descarga completa do capacitor antes do início do ensaio
  digitalWrite(PIN_RELE, LOW);
  delay(3000); 

  // 2. Dispara o acionamento do relé
  digitalWrite(PIN_RELE, HIGH);
  
  // 3. MICRO-COMPENSAÇÃO DO PROTEUS
  // Pequeno ajuste para compensar o atraso de fechamento do modelo do relé.
  // Evita que a curva comece "do nada" cortando o início da subida de tensão.
  delayMicroseconds(1000); 

  // 4. CAPTURA DOS PONTOS (Janela de tempo otimizada para 4700uF)
  for (int idx = 0; idx < NUM_SAMPLES; idx++) {
    raw_v[idx] = analogRead(PIN_SENS_V);
    raw_i[idx] = analogRead(PIN_SENS_I);
    
    // Intervalo reduzido para espalhar os pontos na transição (joelho da curva)
    // Evita o travamento repetitivo de dados idênticos no final do ensaio.
    delayMicroseconds(280); 
  }
  
  // 5. Retorna o relé para a posição de descarga imediatamente
  digitalWrite(PIN_RELE, LOW);
  
  // 6. PROCESSAMENTO E ENVIO DOS DADOS (Padrão estruturado CSV para o Python)
  Serial.println("START_DATA");
  
  for (int idx = 0; idx < NUM_SAMPLES; idx++) {
    // Conversão e Cálculo de Tensão do Painel (Volt)
    float v_adc = (raw_v[idx] * VREF) / 1023.0;
    float tensao = v_adc * DIVIDER_RATIO;
    
    // Conversão e Cálculo de Corrente Real (Ampere)
    float i_adc = (raw_i[idx] * VREF) / 1023.0; 
    float tensao_shunt = i_adc / OPA_GAIN;      
    float corrente = tensao_shunt / SHUNT_RESISTANCE; 
    
    // Filtro para pequenos ruídos de fundo perto de zero
    if (corrente < 0.05) corrente = 0.0; 

    // Cálculo de Potência Instantânea (Watt)
    float potencia = tensao * corrente;

    // Transmissão das colunas
    Serial.print(tensao, 2);
    Serial.print(",");
    Serial.print(corrente, 2);
    Serial.print(",");
    Serial.println(potencia, 2);
  }
  
  Serial.println("END_DATA");
  Serial.println(">>> Ensaio finalizado. <<<");
}