import requests

url = "http://localhost:5000/api/upload-vendas"

# Simula o conteúdo do arquivo conforme layout Equals (separado por ;)
# Exemplo: NSR;ID_LOJA;DATA;ID_VENDA_ERP;...;VALOR
conteudo_csv = """1;LOJA01;20260102;VENDA123;;Cliente Teste;12345678900;;;;;;;;;;;;;;;;;150.50
2;LOJA01;20260102;VENDA124;;Cliente Dois;98765432100;;;;;;;;;;;;;;;;;200.00"""

# Cria um arquivo temporário em memória para enviar
files = {
    'file': ('20260102-000000001.txt', conteudo_csv, 'text/plain')
}

try:
    print("📤 Enviando arquivo simulado...")
    response = requests.post(url, files=files)
    print(f"Resposta: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Erro: {e}")