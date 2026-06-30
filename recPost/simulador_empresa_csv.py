from flask import Flask, request, render_template_string
from datetime import datetime

app = Flask(__name__)

# Variável para guardar o conteúdo do arquivo de texto/csv
ultimo_arquivo_recebido = {
    "info": "Aguardando envio do arquivo CSV/TXT...",
    "conteudo": ""
}

# ---------------------------------------------------------
# ENDPOINT: Agora espera um ARQUIVO (Upload)
# ---------------------------------------------------------
@app.route('/api/upload-vendas', methods=['POST'])
def receber_arquivo():
    global ultimo_arquivo_recebido
    
    # Verifica se existe a parte 'file' na requisição
    if 'file' not in request.files:
        return {"erro": "Nenhum arquivo enviado"}, 400
    
    arquivo = request.files['file']
    
    if arquivo.filename == '':
        return {"erro": "Nome do arquivo vazio"}, 400

    # Lê o conteúdo do arquivo
    # O manual exige UTF-8 
    conteudo_bytes = arquivo.read()
    conteudo_texto = conteudo_bytes.decode('utf-8') 
    
    print(f"📄 ARQUIVO RECEBIDO: {arquivo.filename}")
    
    ultimo_arquivo_recebido = {
        "info": f"Recebido em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Nome: {arquivo.filename}",
        "conteudo": conteudo_texto
    }
    
    return {"mensagem": "Arquivo processado com sucesso"}, 200

# ---------------------------------------------------------
# VISUALIZADOR WEB
# ---------------------------------------------------------
@app.route('/')
def ver_painel():
    html_template = """
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8">
        <meta http-equiv="refresh" content="5">
        <title>Monitor Equals (Simulado)</title>
        <style>
            body { font-family: Arial, sans-serif; background-color: #e9ecef; padding: 20px; }
            .container { max-width: 900px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
            h2 { color: #0056b3; border-bottom: 2px solid #0056b3; padding-bottom: 10px;}
            textarea { width: 100%; height: 400px; font-family: 'Consolas', monospace; font-size: 13px; padding: 10px; border: 1px solid #ced4da; background-color: #f8f9fa; color: #333; line-height: 1.5; white-space: pre;}
            .info { font-weight: bold; color: #28a745; margin-bottom: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>📊 Painel de Recepção de Arquivos (Equals)</h2>
            <div class="info">{{ info }}</div>
            <p>Conteúdo do Arquivo (Formato CSV/TXT):</p>
            <textarea readonly>{{ conteudo }}</textarea>
        </div>
    </body>
    </html>
    """
    return render_template_string(html_template, info=ultimo_arquivo_recebido['info'], conteudo=ultimo_arquivo_recebido['conteudo'])

if __name__ == '__main__':
    print("🚀 Servidor de Arquivos rodando na porta 5000!")
    app.run(debug=True, port=5000)