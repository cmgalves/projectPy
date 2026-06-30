import requests

# URL do servidor que acabamos de criar
url = "http://localhost:5000/api/upload"

# Conteúdo simulando o arquivo CSV que você enviou (20190718-000000001.csv)
conteudo_csv = """1;E-commerce;20190718;1;11;Jose;54894214;Obs1_V;Info1_1_V;Info2_1_V;;A;A012345;978894561;AXHTW47995623;987654****3210;1;1;1;CC;11;ObsA_T;Info1_A_T;Info2_A_T;9,99
2;Loja01;20190718;2;22;Maria;98465123;Obs2_V;Info1_2_V;Info2_2_V;;B;194135;874623651;;789456****0123;1;2;2;CD;3;ObsB_T;Info1_B_T;Info2_B_T;14,1"""

# Prepara o envio do arquivo (Multipart Upload)
arquivos = {
    'file': ('20190718-000000001.txt', conteudo_csv, 'text/plain')
}

print("📤 Enviando arquivo para a Equals Simulada...")
try:
    r = requests.post(url, files=arquivos)
    print(f"Resposta: {r.status_code} - {r.text}")
except Exception as e:
    print(f"Erro ao conectar: {e}")