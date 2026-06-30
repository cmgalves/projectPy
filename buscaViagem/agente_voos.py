from amadeus import Client, ResponseError
import smtplib
from email.message import EmailMessage

# 1. Configuração da API Amadeus
amadeus = Client(
    client_id='SUA_API_KEY_AQUI',
    client_secret='SEU_API_SECRET_AQUI'
)

# 2. Configurações do Rastreamento
PRECO_ALVO = 5000.00 # Seu limite máximo em Reais (BRL)
ORIGEM = 'GRU'       # Guarulhos
DESTINO = 'PEK'      # Pequim
DATA_IDA = '2026-10-17'
DATA_VOLTA = '2026-11-14'

def buscar_melhor_preco():
    try:
        response = amadeus.shopping.flight_offers_search.get(
            originLocationCode=ORIGEM,
            destinationLocationCode=DESTINO,
            departureDate=DATA_IDA,
            returnDate=DATA_VOLTA,
            adults=2, # Buscando para duas pessoas
            currencyCode='BRL'
        )
        
        if response.data:
            # A API já retorna os voos ordenados pelo menor preço
            voo_mais_barato = response.data[0]
            preco_total = float(voo_mais_barato['price']['total'])
            return preco_total
        return None
        
    except ResponseError as error:
        print(f"Erro ao consultar a API: {error}")
        return None

def disparar_alerta(preco):
    msg = EmailMessage()
    msg.set_content(f"Excelente notícia! Encontramos voos de {ORIGEM} para {DESTINO} por R$ {preco}. Hora de comprar!")
    msg['Subject'] = 'ALERTA DE PREÇO: Viagem para a China'
    msg['From'] = 'seu_email@gmail.com'
    msg['To'] = 'seu_email@gmail.com'

    try:
        # Conexão com o servidor SMTP do Gmail
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login('seu_email@gmail.com', 'SUA_SENHA_DE_APLICATIVO')
        server.send_message(msg)
        server.quit()
        print("Alerta de preço enviado para o seu e-mail com sucesso.")
    except Exception as e:
        print(f"Falha ao enviar o e-mail: {e}")

if __name__ == '__main__':
    preco_atual = buscar_melhor_preco()
    
    if preco_atual:
        print(f"O menor preço encontrado hoje é: R$ {preco_atual}")
        if preco_atual <= PRECO_ALVO:
            disparar_alerta(preco_atual)
        else:
            print("Preço ainda está alto. Nenhuma ação tomada.")
    else:
        print("Nenhum voo encontrado para as datas e rota especificadas.")