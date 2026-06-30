# controleMonitores

Controle de entrada de monitor (DP/HDMI) em Windows usando DDC/CI via Python.

## Interface visual (desktop)

Execute a tela desktop:

```bash
python monitor_input_gui.py
```

Na interface voce pode:

- Atualizar lista de monitores
- Selecionar entrada (`dp`, `hdmi1`, `hdmi2`, `auto`)
- Aplicar no monitor selecionado
- Aplicar em todos
- Usar botoes rapidos DP e HDMI1

## Gerar executavel (.exe)

Opcao 1 (mais simples):

1. Clique duas vezes em `build_exe.bat`
2. Aguarde o processo terminar
3. Abra `dist\\ControleMonitores.exe`

Opcao 2 (PowerShell):

```powershell
./build_exe.ps1
```

Arquivos de build:

- `requirements-build.txt` (PyInstaller)
- `build_exe.ps1` (script principal)
- `build_exe.bat` (atalho de duplo clique)

Se aparecer bloqueio de execucao do PowerShell, rode:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Requisitos

- Windows
- Python 3.10+
- Monitor com suporte a DDC/CI
- DDC/CI habilitado no menu OSD do monitor

Se o PowerShell mostrar "Python was not found" ao gerar o executavel, instale Python do site python.org ou pelo Microsoft Store com o alias de execucao habilitado desativado, e rode o build novamente.

## Uso

Liste os monitores:

```bash
python monitor_input_switch.py list
```

Troque um monitor especifico para HDMI1:

```bash
python monitor_input_switch.py set --monitor 0 --input hdmi1
```

Troque usando nome parcial (ex: Dell) para DP:

```bash
python monitor_input_switch.py set --name Dell --input dp
```

Troque todos para HDMI1:

```bash
python monitor_input_switch.py set --all --input hdmi1
```

Tambem aceita valor hexadecimal direto:

```bash
python monitor_input_switch.py set --monitor 1 --input 0x11
```

## Valores comuns de entrada (VCP 0x60)

- `dp` -> `0x0F`
- `hdmi1` -> `0x11`
- `hdmi2` -> `0x12`

Obs: Alguns monitores usam mapeamentos diferentes. Use o menu OSD e teste os valores.

## Dica para seu cenario (2 PCs, 2 monitores)

Se o monitor principal esta no DP no PC A e voce quer mudar para HDMI (PC B):

```bash
python monitor_input_switch.py set --monitor 0 --input hdmi1
```

Se quiser voltar para DP:

```bash
python monitor_input_switch.py set --monitor 0 --input dp
```
