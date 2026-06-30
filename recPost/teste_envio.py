import requests
import json

# URL do seu servidor (Endpoint)
url = "http://localhost:5000/api/financeiro"

# O Payload (os dados que sairiam do Protheus)
payload_protheus = {
    "empresa": "Simulação LTDA",
    "titulo": "FIN00123",
    "cliente": "CLIENTE TESTE S.A.",
    "valor": 1500.50,
    "vencimento": "2026-01-15",
    "natureza": "SERVICOS"
}

try:
    print("📤 Enviando dados para o servidor...")
    response = requests.post(url, json=payload_protheus)
    
    if response.status_code == 200:
        print("✅ Sucesso! O servidor respondeu:")
        print(response.json())
    else:
        print(f"❌ Erro: {response.status_code}")
except Exception as e:
    print(f"❌ Não foi possível conectar: {e}")