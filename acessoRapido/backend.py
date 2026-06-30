import threading
import time
from flask import Flask, jsonify, request
from flask_cors import CORS

# Importamos do seu arquivo original as rotinas que não dependem da interface do Tkinter
from app import (
    read_config, log, _run_protheus_services, 
    _open_forticlient_if_needed, _paste_vpn_fields, 
    gerar_cnpj_valido, gerar_cpf_valido, execute_action
)

api = Flask(__name__)
CORS(api) # Permite que o Angular (localhost:4200) faça requisições para o Flask (localhost:5000)

@api.route('/api/config', methods=['GET'])
def get_config():
    tempo_espera_ms, logins, protheus_services = read_config()
    return jsonify({
        "tempo_espera_ms": tempo_espera_ms,
        "logins": logins,
        "protheus_services": protheus_services
    })

@api.route('/api/protheus', methods=['POST'])
def protheus_action():
    data = request.json
    action = data.get('action') # 'start' ou 'stop'
    _, _, services = read_config()
    
    def task():
        _run_protheus_services(action, services)
        log(f"Protheus {action} concluído.")
        
    threading.Thread(target=task, daemon=True).start()
    return jsonify({"status": "success", "message": f"Ação '{action}' enviada aos serviços."})

@api.route('/api/login', methods=['POST'])
def do_login():
    data = request.json
    desc = data.get('descricao', '').upper()
    user = data.get('user', '')
    senha = data.get('senha', '')
    tempo_espera_ms = data.get('tempo_espera_ms', 1800)
    tab_count = data.get('tab', 0)
    enter_count = data.get('enter', 0)

    def task():
        is_forticlient = "VPN HIDRO01" in desc
        if is_forticlient:
            ok = _open_forticlient_if_needed()
            time.sleep(1.0 if ok else tempo_espera_ms / 1000.0)
        else:
            time.sleep(tempo_espera_ms / 1000.0)

        # Adaptação para geração de documentos e execução
        execute_action(user, senha, None, tab_after_last=False, post_tab_count=tab_count, post_enter_count=enter_count)
        log(f"Acesso rápido concluído para: {desc}")

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"status": "success", "message": "Ação de preenchimento agendada."})

if __name__ == '__main__':
    log("Iniciando servidor local para o Frontend Angular...")
    api.run(port=5000)