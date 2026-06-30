from flask import Flask, request, render_template_string
import json
from datetime import datetime

app = Flask(__name__)

# Variável global para armazenar o último dado recebido (memória temporária)
ultimo_dado_recebido = {
    "status": "Aguardando dados do Protheus...",
    "data_hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
}

# ---------------------------------------------------------
# ENDPOINT 1: Onde o Protheus vai "bater" (POST)
# ---------------------------------------------------------
@app.route('/api/financeiro', methods=['POST'])
def receber_dados():
    global ultimo_dado_recebido
    
    # Pega o JSON que foi enviado
    dados = request.json
    
    # Atualiza nossa variável com carimbo de data/hora
    ultimo_dado_recebido = {
        "recebido_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "conteudo_payload": dados
    }
    
    print(f"💰 DADO RECEBIDO: {dados}") # Mostra no terminal também
    
    # Responde para o Protheus que deu tudo certo
    return {"mensagem": "Dados recebidos com sucesso pela empresa parceira!", "codigo": 200}, 200

# ---------------------------------------------------------
# ENDPOINT 2: Onde você vai olhar no navegador (GET)
# ---------------------------------------------------------
@app.route('/')
def ver_painel():
    # HTML simples com atualização automática (meta refresh)
    html_template = """
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8">
        <meta http-equiv="refresh" content="3"> <title>Monitor Financeiro Simulado</title>
        <style>
            body { font-family: Arial, sans-serif; background-color: #f4f4f9; padding: 20px; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
            h1 { color: #2c3e50; }
            textarea { width: 100%; height: 300px; font-family: 'Courier New', monospace; font-size: 14px; padding: 10px; border: 1px solid #ccc; border-radius: 4px; background-color: #272822; color: #f8f8f2;}
            .status { font-size: 12px; color: #666; margin-bottom: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏢 Painel da Empresa Parceira</h1>
            <p>Este painel simula o sistema que receberá os dados do Protheus.</p>
            
            <div class="status">Última atualização da tela: {{ agora }}</div>
            
            <h3>JSON Recebido (Payload):</h3>
            <textarea readonly>{{ dados_formatados }}</textarea>
        </div>
    </body>
    </html>
    """
    
    # Formata o JSON para ficar bonito na tela (indentado)
    json_bonito = json.dumps(ultimo_dado_recebido, indent=4, ensure_ascii=False)
    
    return render_template_string(html_template, dados_formatados=json_bonito, agora=datetime.now().strftime("%H:%M:%S"))

if __name__ == '__main__':
    # Roda o servidor na porta 5000 acessível localmente
    print("🚀 Servidor da Empresa Simulada rodando!")
    print("👀 Acesse no navegador: http://localhost:5000")
    print("📡 Endpoint para o Protheus: http://localhost:5000/api/financeiro")
    app.run(debug=True, port=5000)