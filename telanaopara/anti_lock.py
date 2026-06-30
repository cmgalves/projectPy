import pyautogui
import time
from datetime import datetime

# Configuração do tempo de inatividade (4 minutos = 240 segundos)
# Sugiro colocar uns 10 segundos a menos para garantir (ex: 3)
TEMPO_ESPERA = 3 

print(f"--- Script Anti-Bloqueio Iniciado ---")
print(f"Monitorando inatividade a cada {TEMPO_ESPERA} segundos.")
print("Pressione CTRL+C no terminal para encerrar.\n")

try:
    while True:
        # 1. Pega a posição atual do mouse
        posicao_anterior = pyautogui.position()
        
        # 2. Aguarda o tempo definido
        time.sleep(TEMPO_ESPERA)
        
        # 3. Pega a posição após a espera
        posicao_atual = pyautogui.position()
        
        # 4. Compara: Se a posição for EXATAMENTE a mesma, o usuário não mexeu
        if posicao_anterior == posicao_atual:
            # Move 10 pixels para a direita e 10 para a esquerda (movimento rápido)
            pyautogui.moveRel(10, 0)
            pyautogui.moveRel(-10, 0)
            
            hora = datetime.now().strftime("%H:%M:%S")
            print(f"[{hora}] Mouse movido automaticamente para evitar bloqueio.")
        else:
            # Se o mouse mudou de lugar, você estava usando, então só reinicia o timer
            # Não fazemos nada, o loop volta ao início
            pass

except KeyboardInterrupt:
    print("\nScript finalizado pelo usuário.")