from flask import Flask, request, render_template_string
from datetime import datetime
import io

app = Flask(__name__)

# Memória para guardar o último arquivo recebido
ultimo_arquivo = {
    "status": "Aguardando arquivo...",
    "nome": "",
    "conteudo": ""
}

# --- ROTA DE RECEBIMENTO (Onde o Protheus vai mandar o arquivo) ---
@app.route('/api/upload', methods=['POST'])
def receber_arquivo():
    global ultimo_arquivo
    
    # Verifica se enviaram um arquivo com o nome 'file' (padrão)
    if 'file' not in request.files:
        return {"erro": "Nenhum arquivo encontrado na requisição"}, 400
    
    arquivo = request.files['file']
    
    if arquivo.filename == '':
        return {"erro": "Nome do arquivo vazio"}, 400

    # Lê e decodifica o arquivo (assumindo UTF-8 conforme manual)
    # Se der erro de encoding, tentamos 'latin-1' como fallback
    try:
        conteudo_texto = arquivo.read().decode('utf-8')
    except UnicodeDecodeError:
        arquivo.seek(0)
        conteudo_texto = arquivo.read().decode('latin-1')

    # Atualiza a tela
    ultimo_arquivo = {
        "status": f"Recebido em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        "nome": arquivo.filename,
        "conteudo": conteudo_texto
    }
    
    print(f"✅ Arquivo recebido: {arquivo.filename}")
    return {"mensagem": "Arquivo recebido com sucesso!", "protocolo": "123456"}, 200

# --- ROTA DE VISUALIZAÇÃO (Onde você vê o resultado) ---
@app.route('/')
def ver_painel():
    html = """
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8">
        <meta http-equiv="refresh" content="5"> <title>Validador Equals (Simulado)</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f0f2f5; padding: 20px; }
            .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); max-width: 900px; margin: 0 auto; }
            h2 { color: #2c3e50; border-bottom: 2px solid #eee; padding-bottom: 10px; }
            .info { color: #007bff; font-weight: bold; margin-bottom: 15px; }
            textarea { width: 100%; height: 400px; font-family: 'Consolas', monospace; font-size: 12px; border: 1px solid #ccc; background: #fafafa; padding: 10px; color: #333; }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>🏢 Painel de Recepção - Equals Simulado</h2>
            <div class="info">{{ status }} | Arquivo: {{ nome }}</div>
            <p>Conteúdo do Arquivo (CSV/TXT):</p>
            <textarea readonly>{{ conteudo }}</textarea>
        </div>
    </body>
    </html>
    """
    return render_template_string(html, **ultimo_arquivo)

if __name__ == '__main__':
    # Roda na porta 5000
    app.run(debug=True, port=5000)