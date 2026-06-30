# Backup em Python (sem ambiente virtual)

Sistema simples de backup incremental por configuracao JSON.

Comportamento:
- Primeira execucao copia tudo para `destino/majic`, `destino/projetos`, `destino/totvs`.
- Proximas execucoes copiam apenas arquivos alterados.
- Quando um arquivo muda, a versao anterior e guardada em `.versions`.
- Sao mantidas 5 versoes por arquivo; na 6a alteracao, a mais antiga e removida.

## Arquivos

- `backup.py`: script principal
- `config.json`: configuracao de origem, destino, versoes e ignore
- `bkp.bat`: execucao com log
- `bkp.vbs`: executa o `bkp.bat` em modo oculto

## Como usar

No PowerShell, dentro da pasta do projeto:

```powershell
python backup.py --config config.json --dry-run
```

Se o teste estiver ok, execute o backup real:

```powershell
python backup.py --config config.json
```

Se `python` nao funcionar no seu Windows, use `py`:

```powershell
py backup.py --config config.json --dry-run
py backup.py --config config.json
```

Execucao simplificada por arquivo batch:

```powershell
bkp.bat
```

Execucao silenciosa pelo VBS:

```powershell
wscript.exe bkp.vbs
```

O batch salva logs em `logs/`.
O ranking de extensoes (Top 3) e salvo em `logs/top.csv`.
O ranking de extensoes por tamanho total (Top 3) e salvo em `logs/top_by_size.csv`.

## Agendar no Windows (Task Scheduler)

Para criar uma tarefa diaria as 11:38 da manha (modo oculto):

```powershell
schtasks /Create /TN "BackupArquivos" /SC DAILY /ST 11:38 /TR "wscript.exe \"e:\majic\python\salvArquivos\bkp.vbs\"" /F
```

Para executar manualmente a tarefa:

```powershell
schtasks /Run /TN "BackupArquivos"
```

## Formato do JSON

```json
{
  "source_folders": ["e:/origem1", "e:/origem2"],
  "destination_folders": ["e:/bkp", "c:/bkp"],
  "file_versions_to_keep": 5,
  "ignore": {
    "files": ["*.tmp", "*.log", "Thumbs.db", "*.mdf", "*.ldf", "*.bak", "~$*"],
    "folders": [".git", "__pycache__", "node_modules"]
  }
}
```

Observacao: `file_versions_to_keep` define quantas versoes anteriores de cada arquivo alterado serao mantidas.
As versoes ficam em `destino/<origem>/.versions/...`.
