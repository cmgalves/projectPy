import json
import tkinter as tk
from tkinter import messagebox
import time
import threading
import os
import sys
import shutil
from datetime import datetime
import pyautogui
import pyperclip
import random
import subprocess
import ctypes
import shlex
from ctypes import wintypes

pyautogui.FAILSAFE = True

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(BASE_DIR, "config_v2.json")
LOG_FILE = os.path.join(BASE_DIR, "acesso_rapido.log")
ELEVATED_START_ARG = "--elevated-start-protheus"
ELEVATED_STOP_ARG = "--elevated-stop-protheus"


def log(msg):
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def abrir_log():
    try:
        if not os.path.exists(LOG_FILE):
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                f.write("")
        os.startfile(LOG_FILE)
    except Exception as e:
        messagebox.showerror("Log", f"Não foi possível abrir o log:\n{e}")


def limpar_log():
    try:
        if not messagebox.askyesno("Limpar log", "Deseja apagar todo o conteúdo do log?"):
            return
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("")
        log("Log limpo pelo usuário.")
        messagebox.showinfo("Log", "Log limpo com sucesso.")
    except Exception as e:
        messagebox.showerror("Log", f"Não foi possível limpar o log:\n{e}")


def _restart_app(root):
    log("Reiniciando o Facilitador de Acesso pelo botão de Restart.")
    try:
        root.destroy()
    except Exception:
        pass
    
    try:
        if getattr(sys, "frozen", False):
            os.startfile(sys.executable)
        else:
            python = sys.executable
            os.execl(python, python, *sys.argv)
    except Exception as e:
        log(f"Erro ao reiniciar aplicação: {e}")


def read_config():
    if not os.path.exists(CONFIG_FILE):
        raise FileNotFoundError(f"Arquivo não encontrado: {CONFIG_FILE}")

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    tempo_espera_ms = int(cfg.get("tempo_espera_ms", 1800))
    logins = cfg.get("logins", [])
    protheus_services = _read_protheus_services(cfg)
    return tempo_espera_ms, logins, protheus_services


def _read_checkpoint_config():
    defaults = {
        "button_text": "VPN DPK",
        "process_names": ["TrGUI.exe", "EPGui.exe", "cpvpn.exe"],
        "exe_candidates": [
            r"C:\Program Files (x86)\CheckPoint\Endpoint Connect\TrGUI.exe",
            r"C:\Program Files\CheckPoint\Endpoint Connect\TrGUI.exe",
            r"C:\Program Files (x86)\CheckPoint\Endpoint Security\Endpoint Connect\TrGUI.exe",
            r"C:\Program Files\CheckPoint\Endpoint Security\Endpoint Connect\TrGUI.exe",
        ],
        "tray_icon_image": "",
        "tray_icon_steps_right": 0,
        "tray_expand_image": "",
        "tray_expand_offset_x": -78,
        "tray_expand_offset_y": -14,
        "menu_connect_hotkey": "",
        "menu_connect_image": "",
        "menu_connect_offset_x": 20,
        "menu_connect_offset_y": 24,
        "wait_after_open_ms": 2000,
    }

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception as e:
        log(f"Falha ao ler configuração da VPN DPK: {e}")
        return defaults

    checkpoint_cfg = cfg.get("checkpoint", {}) or {}
    if not isinstance(checkpoint_cfg, dict):
        return defaults

    merged = dict(defaults)
    merged.update(checkpoint_cfg)

    process_names = merged.get("process_names", defaults["process_names"])
    if not isinstance(process_names, list) or not process_names:
        process_names = defaults["process_names"]
    merged["process_names"] = [str(p).strip() for p in process_names if str(p).strip()]

    exe_candidates = merged.get("exe_candidates", defaults["exe_candidates"])
    if not isinstance(exe_candidates, list) or not exe_candidates:
        exe_candidates = defaults["exe_candidates"]
    merged["exe_candidates"] = [str(p).strip() for p in exe_candidates if str(p).strip()]

    merged["tray_icon_steps_right"] = max(0, int(merged.get("tray_icon_steps_right", 0) or 0))
    merged["wait_after_open_ms"] = max(500, int(merged.get("wait_after_open_ms", 2000) or 2000))
    merged["tray_expand_offset_x"] = int(merged.get("tray_expand_offset_x", -78) or -78)
    merged["tray_expand_offset_y"] = int(merged.get("tray_expand_offset_y", -14) or -14)
    merged["menu_connect_offset_x"] = int(merged.get("menu_connect_offset_x", 20) or 20)
    merged["menu_connect_offset_y"] = int(merged.get("menu_connect_offset_y", 24) or 24)

    hotkey = str(merged.get("menu_connect_hotkey", "l") or "l").strip().lower()
    merged["menu_connect_hotkey"] = hotkey[:1] if hotkey else ""

    tray_icon_image = str(merged.get("tray_icon_image", "") or "").strip()
    if tray_icon_image and not os.path.isabs(tray_icon_image):
        tray_icon_image = os.path.join(BASE_DIR, tray_icon_image)
    merged["tray_icon_image"] = tray_icon_image

    tray_expand_image = str(merged.get("tray_expand_image", "") or "").strip()
    if tray_expand_image and not os.path.isabs(tray_expand_image):
        tray_expand_image = os.path.join(BASE_DIR, tray_expand_image)
    merged["tray_expand_image"] = tray_expand_image

    menu_connect_image = str(merged.get("menu_connect_image", "") or "").strip()
    if menu_connect_image and not os.path.isabs(menu_connect_image):
        menu_connect_image = os.path.join(BASE_DIR, menu_connect_image)
    merged["menu_connect_image"] = menu_connect_image

    merged["button_text"] = str(merged.get("button_text", "VPN DPK") or "VPN DPK").strip() or "VPN DPK"
    return merged


def _normalize_args(raw_args):
    if isinstance(raw_args, list):
        return [str(arg).strip() for arg in raw_args if str(arg).strip()]
    if isinstance(raw_args, str) and raw_args.strip():
        return shlex.split(raw_args, posix=False)
    return []


def _read_protheus_services(cfg):
    protheus_cfg = cfg.get("protheus", {}) or {}
    services = []

    for item in protheus_cfg.get("services", []):
        if not isinstance(item, dict):
            continue

        name = str(item.get("name", "")).strip()
        path = str(item.get("path", "")).strip()
        exe = str(item.get("exe", "")).strip()
        if not name or not path or not exe:
            continue

        services.append(
            {
                "name": name,
                "path": path,
                "exe": exe,
                "args": _normalize_args(item.get("args", ["-console"])),
                "window_title": str(item.get("window_title", name)).strip() or name,
                "process_name": str(item.get("process_name", exe)).strip() or exe,
                "run_as_admin": bool(item.get("run_as_admin", False)),
            }
        )

    return services


def gerar_cpf_valido():
    nums = [random.randint(0, 9) for _ in range(9)]

    soma = sum((10 - i) * n for i, n in enumerate(nums))
    d1 = 11 - (soma % 11)
    d1 = 0 if d1 >= 10 else d1
    nums.append(d1)

    soma = sum((11 - i) * n for i, n in enumerate(nums))
    d2 = 11 - (soma % 11)
    d2 = 0 if d2 >= 10 else d2
    nums.append(d2)

    return "".join(map(str, nums))


def gerar_cnpj_valido():
    base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]

    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(n * p for n, p in zip(base, pesos1))
    d1 = 11 - (soma % 11)
    d1 = 0 if d1 >= 10 else d1
    base.append(d1)

    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(n * p for n, p in zip(base, pesos2))
    d2 = 11 - (soma % 11)
    d2 = 0 if d2 >= 10 else d2
    base.append(d2)

    return "".join(map(str, base))


def _paste_fields_with_tab(fields, tab_after_last=False):
    old_clipboard = pyperclip.paste()
    try:
        for i, value in enumerate(fields):
            pyperclip.copy(value or "")
            time.sleep(0.3)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.35)
            if i < len(fields) - 1:
                pyautogui.press("tab")
                time.sleep(0.25)

        if tab_after_last and fields:
            pyautogui.press("tab")
            time.sleep(0.25)
    finally:
        time.sleep(0.2)
        try:
            pyperclip.copy(old_clipboard)
        except Exception:
            pass


def _type_user_then_paste_password(user, senha, tab_after_last=False):
    old_clipboard = pyperclip.paste()
    try:
        pyperclip.copy(user or "")
        time.sleep(0.4)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.6)
        
        pyautogui.press("tab")
        time.sleep(0.5)

        pyperclip.copy(senha or "")
        time.sleep(0.4)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.6)

        if tab_after_last:
            pyautogui.press("tab")
            time.sleep(0.3)
    finally:
        time.sleep(0.2)
        try:
            pyperclip.copy(old_clipboard)
        except Exception:
            pass


# ...existing code...
def _paste_vpn_fields(vpn_name, user, senha):
    """
    HIDRO01 -> TAB -> TAB -> TAB -> usuário -> TAB -> senha -> TAB -> TAB -> ENTER
    """
    old_clipboard = pyperclip.paste()
    try:
        pyperclip.copy(vpn_name or "")
        time.sleep(0.3)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.35)

        pyautogui.press("tab"); time.sleep(0.20)
        pyautogui.press("tab"); time.sleep(0.20)
        pyautogui.press("tab"); time.sleep(0.20)

        pyperclip.copy(user or "")
        time.sleep(0.3)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.35)

        pyautogui.press("tab")
        time.sleep(0.20)

        pyperclip.copy(senha or "")
        time.sleep(0.3)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.35)

        pyautogui.press("tab"); time.sleep(0.18)
        pyautogui.press("tab"); time.sleep(0.18)
        pyautogui.press("enter"); time.sleep(0.20)
    finally:
        try:
            pyperclip.copy(old_clipboard)
        except Exception:
            pass
        
# ...existing code...


def _press_post_keys(tab_count=0, enter_count=0):
    for _ in range(max(0, int(tab_count))):
        pyautogui.press("tab")
        time.sleep(0.12)

    for _ in range(max(0, int(enter_count))):
        pyautogui.press("enter")
        time.sleep(0.12)


def execute_action(user, senha, root, tab_after_last=False, post_tab_count=0, post_enter_count=0):
    if not user and not senha:
        return
    _type_user_then_paste_password(user, senha, tab_after_last=tab_after_last)
    _press_post_keys(post_tab_count, post_enter_count)


def _iter_visible_windows():
    user32 = ctypes.windll.user32
    windows = []

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)

    def foreach_window(hwnd, lParam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buff, length + 1)
        title = buff.value.strip()
        if title:
            windows.append((hwnd, title))
        return True

    user32.EnumWindows(EnumWindowsProc(foreach_window), 0)
    return windows


_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_MAX_PATH = 260


def _get_process_basename(pid, cache=None):
    if cache is not None and pid in cache:
        return cache[pid]

    kernel32 = ctypes.windll.kernel32
    image_name = ""
    h_process = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if h_process:
        try:
            size = wintypes.DWORD(_MAX_PATH)
            buf = ctypes.create_unicode_buffer(_MAX_PATH)
            ok = kernel32.QueryFullProcessImageNameW(h_process, 0, buf, ctypes.byref(size))
            if ok:
                image_name = os.path.basename(buf.value).lower()
        finally:
            kernel32.CloseHandle(h_process)

    if cache is not None:
        cache[pid] = image_name
    return image_name


def _iter_visible_windows_detailed(include_untitled=False):
    user32 = ctypes.windll.user32
    windows = []
    pid_cache = {}

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)

    def foreach_window(hwnd, lParam):
        if not user32.IsWindowVisible(hwnd):
            return True

        length = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value.strip()

        if not title and not include_untitled:
            return True

        proc_id = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        pid = proc_id.value
        exe_name = _get_process_basename(pid, cache=pid_cache)
        windows.append((hwnd, title, pid, exe_name))
        return True

    user32.EnumWindows(EnumWindowsProc(foreach_window), 0)
    return windows


def _find_window_by_keywords(keywords, exclude_keywords=None):
    exclude_keywords = exclude_keywords or []
    for hwnd, title in _iter_visible_windows():
        t = title.lower()
        if any(x.lower() in t for x in exclude_keywords):
            continue
        if any(k.lower() in t for k in keywords):
            return hwnd, title
    return None, None


def _find_window_by_pid(pid):
    for hwnd, title, win_pid, _exe in _iter_visible_windows_detailed(include_untitled=True):
        if win_pid != pid:
            continue
        t = (title or "").lower()
        if "error" in t or "javascript" in t:
            continue
        return hwnd, (title or "<sem_titulo>")
    return None, None


def _find_window_by_process_names(process_names):
    wanted = {p.lower() for p in process_names}
    for hwnd, title, _pid, exe_name in _iter_visible_windows_detailed(include_untitled=True):
        if exe_name in wanted:
            t = (title or "").lower()
            if "error" in t or "javascript" in t:
                continue
            return hwnd, (title or f"<sem_titulo:{exe_name}>")
    return None, None


def _focus_hwnd(hwnd):
    user32 = ctypes.windll.user32
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)
    return True


def _focus_forticlient_window(log_not_found=True):
    keywords = [
        "FortiClient",
        "FortiClient VPN",
        "FortiClient Console",
        "Zero Trust Fabric Agent",
        "Fabric Agent",
        "Remote Access",
    ]
    exclude = ["error", "javascript error"]
    hwnd, title = _find_window_by_keywords(keywords, exclude)
    if not hwnd:
        hwnd, title = _find_window_by_process_names(["FortiClient.exe", "FortiTray.exe"])
    if not hwnd:
        if log_not_found:
            log("FortiClient: janela não encontrada.")
        return False

    _focus_hwnd(hwnd)
    log(f"FortiClient: janela focada (hwnd={hwnd}, title='{title}').")
    return True



def _is_valid_forticlient_install(exe_path: str) -> bool:
    if not exe_path or not os.path.exists(exe_path):
        return False
    base = os.path.dirname(exe_path)
    return (
        os.path.exists(os.path.join(base, "resources", "app.asar"))
        or os.path.exists(os.path.join(base, "resources", "app.asar.unpacked"))
    )


def _resolve_forticlient_exe():
    # Evita usar BASE_DIR no .exe para não abrir cópia inválida.
    candidates = [
        r"C:\Program Files\Fortinet\FortiClient\FortiClient.exe",
        r"C:\Program Files (x86)\Fortinet\FortiClient\FortiClient.exe",
    ]
    for exe in candidates:
        if _is_valid_forticlient_install(exe):
            return exe
    return None


def _is_forticlient_process_running():
    """Verifica se FortiClient.exe ou FortiTray.exe ja esta em execucao."""
    forti_exes = ["FortiClient.exe", "FortiTray.exe"]
    try:
        for name in forti_exes:
            out = subprocess.check_output(
                ["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH", "/FO", "CSV"],
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            ).decode(errors="ignore")
            if name.lower() in out.lower():
                return True
    except Exception:
        pass
    return False


def _is_process_running(process_name):
    if not process_name:
        return False

    try:
        completed = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH", "/FO", "CSV"],
            capture_output=True,
            text=True,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception as e:
        log(f"Falha ao consultar processo {process_name}: {e}")
        return False

    output = (completed.stdout or "").lower()
    return process_name.lower() in output


def _is_any_process_running(process_names):
    for name in process_names:
        if _is_process_running(name):
            return True
    return False


def _resolve_checkpoint_exe(exe_candidates):
    for exe_path in exe_candidates:
        if os.path.exists(exe_path):
            return exe_path
    return None


def _open_checkpoint_if_needed(checkpoint_cfg):
    process_names = checkpoint_cfg.get("process_names", [])
    if _is_any_process_running(process_names):
        log("Check Point: processo já em execução.")
        return True

    exe_path = _resolve_checkpoint_exe(checkpoint_cfg.get("exe_candidates", []))
    if not exe_path:
        log("Check Point: executável não encontrado nos caminhos configurados.")
        return False

    try:
        log(f"Abrindo Check Point em: {exe_path}")
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen(
            [exe_path],
            cwd=os.path.dirname(exe_path),
            shell=False,
            creationflags=flags,
        )
        return True
    except Exception as e:
        log(f"Falha ao abrir Check Point: {e}")
        return False


def _extract_checkpoint_icon_if_needed(checkpoint_cfg):
    tray_icon_image = checkpoint_cfg.get("tray_icon_image", "")
    if not tray_icon_image:
        return
    
    # Se ja existe, nao faz nada
    if os.path.exists(tray_icon_image):
        return
        
    # Tenta achar o executavel candidato
    exe_path = _resolve_checkpoint_exe(checkpoint_cfg.get("exe_candidates", []))
    if not exe_path or not os.path.exists(exe_path):
        log("Extração de ícone: executável do Check Point não encontrado.")
        return
        
    try:
        import win32ui
        import win32gui
        import win32con
        from PIL import Image
        
        log(f"Extraindo ícone original de: {exe_path} para {tray_icon_image}")
        large, small = win32gui.ExtractIconEx(exe_path, 0, 1)
        if not small:
            log("Extração de ícone: nenhum ícone extraído.")
            return
            
        hicon = small[0]
        ico_x, ico_y = 16, 16
        
        hdc = win32ui.CreateDCFromHandle(win32gui.GetDC(0))
        hbmp = win32ui.CreateBitmap()
        hbmp.CreateCompatibleBitmap(hdc, ico_x, ico_y)
        
        mem_hdc = hdc.CreateCompatibleDC()
        old_bmp = mem_hdc.SelectObject(hbmp)
        
        win32gui.DrawIconEx(mem_hdc.GetSafeHdc(), 0, 0, hicon, ico_x, ico_y, 0, None, win32con.DI_NORMAL)
        
        bmpstr = hbmp.GetBitmapBits(True)
        img = Image.frombuffer('RGBA', (ico_x, ico_y), bmpstr, 'raw', 'BGRA', 0, 1)
        
        # Garante que a pasta pai exista
        os.makedirs(os.path.dirname(os.path.abspath(tray_icon_image)), exist_ok=True)
        img.save(tray_icon_image, 'PNG')
        
        # Limpeza
        mem_hdc.SelectObject(old_bmp)
        mem_hdc.DeleteDC()
        hdc.DeleteDC()
        win32gui.DestroyIcon(hicon)
        if large:
            for lh in large:
                win32gui.DestroyIcon(lh)
                
        log("Ícone extraído com sucesso na inicialização!")
    except Exception as e:
        log(f"Erro ao extrair ícone do Check Point: {e}")


def _find_tray_chevron_coords():
    try:
        import win32gui
        
        tray_hwnd = win32gui.FindWindow("Shell_TrayWnd", None)
        if not tray_hwnd:
            return None
            
        notify_hwnd = win32gui.FindWindowEx(tray_hwnd, 0, "TrayNotifyWnd", None)
        if not notify_hwnd:
            return None
            
        # Obtém o retângulo da área de notificação
        rect = win32gui.GetWindowRect(notify_hwnd)
        # rect é (left, top, right, bottom)
        
        # A setinha de expansão (chevron) fica no canto esquerdo da área de notificação.
        # Geralmente tem cerca de 20 a 30 pixels de largura. Clicar a 18 pixels
        # para a direita da borda esquerda é tiro certeiro!
        x = rect[0] + 18
        y = (rect[1] + rect[3]) // 2
        
        log(f"Check Point: coordenadas da setinha calculadas dinamicamente: X={x}, Y={y} (Baseadas no TrayNotifyWnd {rect})")
        return x, y
    except Exception as e:
        log(f"Erro ao localizar dinamicamente o chevron da bandeja: {e}")
    return None


def _connect_checkpoint_via_tray(checkpoint_cfg):
    # Garante que a imagem do ícone exista no disco antes de começar
    _extract_checkpoint_icon_if_needed(checkpoint_cfg)

    tray_expand_image = checkpoint_cfg.get("tray_expand_image", "")
    tray_expand_offset_x = checkpoint_cfg.get("tray_expand_offset_x", -78)
    tray_expand_offset_y = checkpoint_cfg.get("tray_expand_offset_y", -14)
    tray_icon_image = checkpoint_cfg.get("tray_icon_image", "")
    menu_connect_image = checkpoint_cfg.get("menu_connect_image", "")
    offset_x = checkpoint_cfg.get("menu_connect_offset_x", 20)
    offset_y = checkpoint_cfg.get("menu_connect_offset_y", 24)
    hotkey = checkpoint_cfg.get("menu_connect_hotkey", "l")

    import win32gui

    def _open_tray_overflow():
        # Tenta achar dinamicamente o chevron pelo win32gui
        chevron_coords = _find_tray_chevron_coords()
        if chevron_coords:
            log(f"Check Point: clicando na setinha (chevron) da bandeja em {chevron_coords}")
            pyautogui.moveTo(chevron_coords[0], chevron_coords[1], duration=0.1)
            pyautogui.click(button="left")
            time.sleep(0.35)
            return True

        if tray_expand_image and os.path.exists(tray_expand_image):
            log(f"Check Point: tentando localizar setinha da bandeja por imagem: {tray_expand_image}")
            for _ in range(6):
                try:
                    expand_location = pyautogui.locateCenterOnScreen(tray_expand_image)
                except Exception as e:
                    log(f"Falha ao localizar setinha por imagem: {e}")
                    expand_location = None

                if expand_location:
                    pyautogui.moveTo(expand_location.x, expand_location.y, duration=0.1)
                    pyautogui.click(button="left")
                    time.sleep(0.35)
                    return True
                time.sleep(0.2)

        # Fallback: clica na posição típica da setinha próxima ao relógio.
        screen_w, screen_h = pyautogui.size()
        click_x = max(0, min(screen_w - 1, int(screen_w + tray_expand_offset_x)))
        click_y = max(0, min(screen_h - 1, int(screen_h + tray_expand_offset_y)))
        log(f"Check Point: setinha não encontrada via API. Clicando no fallback em ({click_x}, {click_y})")
        pyautogui.moveTo(click_x, click_y, duration=0.1)
        pyautogui.click(button="left")
        time.sleep(0.35)
        return True

    def _click_connect_from_context_menu(anchor_x, anchor_y):
        # 1. Pressiona a tecla de atalho configurada (muito mais robusto que mouse)
        if hotkey:
            log(f"Check Point: enviando atalho de teclado '{hotkey}' para o menu de contexto")
            pyautogui.press(hotkey)
            time.sleep(0.2)
            # Como a hotkey executa a acao, o menu fecha. Retornamos True se acionado.
            return True

        # Fallback por imagem
        if menu_connect_image and os.path.exists(menu_connect_image):
            log(f"Check Point: tentando localizar 'Ligar' por imagem: {menu_connect_image}")
            for _ in range(5):
                try:
                    connect_location = pyautogui.locateCenterOnScreen(menu_connect_image)
                except Exception as e:
                    log(f"Falha ao localizar 'Ligar' por imagem: {e}")
                    connect_location = None

                if connect_location:
                    pyautogui.moveTo(connect_location.x, connect_location.y, duration=0.15)
                    pyautogui.click(button="left")
                    return True
                time.sleep(0.2)

        # Fallback por offset do mouse
        click_x = int(anchor_x + offset_x)
        click_y = int(anchor_y + offset_y)
        log(f"Check Point: clicando na coordenada relativa do menu em ({click_x}, {click_y})")
        pyautogui.moveTo(click_x, click_y, duration=0.1)
        pyautogui.click(button="left")
        return True

    # Tenta achar o ícone da VPN diretamente na tela (caso esteja fixo na barra de tarefas)
    location = None
    if tray_icon_image and os.path.exists(tray_icon_image):
        log("Check Point: procurando ícone diretamente na barra de tarefas principal...")
        try:
            location = pyautogui.locateCenterOnScreen(tray_icon_image)
        except Exception as e:
            log(f"Falha ao localizar diretamente na barra: {e}")
            
    if location:
        log(f"Check Point: ícone localizado diretamente em ({location.x}, {location.y}). Clicando com botão direito.")
        pyautogui.moveTo(location.x, location.y, duration=0.15)
        pyautogui.click(button="right")
        time.sleep(0.35)
        return _click_connect_from_context_menu(location.x, location.y)

    # Se não encontrou direto, executa o fluxo da bandeja (setinha) como fallback
    log("Check Point: ícone não encontrado diretamente. Abrindo a setinha da bandeja...")
    _open_tray_overflow()

    # Tenta achar a janela de overflow para delimitar a busca da imagem
    region = None
    try:
        overflow_hwnd = win32gui.FindWindow("NotifyIconOverflowWindow", None)
        if overflow_hwnd and win32gui.IsWindowVisible(overflow_hwnd):
            rect = win32gui.GetWindowRect(overflow_hwnd)
            region = (rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1])
            log(f"Check Point: delimitando busca do icone a janela de overflow: {region}")
    except Exception as e:
        log(f"Falha ao detectar janela de overflow: {e}")

    if tray_icon_image and os.path.exists(tray_icon_image):
        log(f"Check Point: tentando localizar ícone pela imagem: {tray_icon_image}")
        for _ in range(6):
            try:
                if region:
                    location = pyautogui.locateCenterOnScreen(tray_icon_image, region=region)
                    if not location:
                        # Fallback se a regiao calculada falhar (ex: diferencas de DPI)
                        location = pyautogui.locateCenterOnScreen(tray_icon_image)
                else:
                    location = pyautogui.locateCenterOnScreen(tray_icon_image)
            except Exception as e:
                log(f"Falha ao localizar ícone por imagem: {e}")
                location = None

            if location:
                log(f"Check Point: icone localizado em ({location.x}, {location.y}). Clicando com botao direito.")
                pyautogui.moveTo(location.x, location.y, duration=0.15)
                pyautogui.click(button="right")
                time.sleep(0.35)
                return _click_connect_from_context_menu(location.x, location.y)

            time.sleep(0.35)

        log("Check Point: imagem do ícone não encontrada na tela.")

    # Fallback por teclado (quando imagem do ícone não foi configurada ou não foi encontrada na tela).
    log("Check Point: executando fallback por teclado completo.")
    pyautogui.hotkey("win", "b")
    time.sleep(0.35)

    for _ in range(checkpoint_cfg.get("tray_icon_steps_right", 0)):
        pyautogui.press("right")
        time.sleep(0.12)

    pyautogui.press("apps")
    time.sleep(0.25)
    if hotkey:
        pyautogui.press(hotkey)
        time.sleep(0.2)

    # Tenta clicar na opção "Ligar" relativa ao canto inferior direito da tela como último recurso
    screen_w, screen_h = pyautogui.size()
    anchor_x = max(0, screen_w - 200)
    anchor_y = max(0, screen_h - 120)
    ok = _click_connect_from_context_menu(anchor_x, anchor_y)
    if not ok:
        raise RuntimeError("Não foi possível clicar na opção 'Ligar' no menu da VPN.")
    return True


def _run_vpn_dpk_action(root, trigger_button):
    checkpoint_cfg = _read_checkpoint_config()
    original_text = trigger_button.cget("text")
    original_bg = trigger_button.cget("bg")
    _set_buttons_state(root, "disabled", keep_enabled={trigger_button})

    def finish(button_text, button_bg, title, summary, error=False):
        def _finish():
            trigger_button.config(text=button_text, bg=button_bg)
            _set_buttons_state(root, "normal")
            if error:
                messagebox.showerror(title, summary)
            else:
                messagebox.showinfo(title, summary)
        root.after(0, _finish)

    def task():
        try:
            trigger_button.config(text="Conectando VPN...", bg="#FBBF24")
            
            # Resolve o caminho do trac.exe a partir do executável do Check Point
            exe_path = _resolve_checkpoint_exe(checkpoint_cfg.get("exe_candidates", []))
            trac_path = None
            if exe_path:
                trac_path = os.path.join(os.path.dirname(exe_path), "trac.exe")
                
            if trac_path and os.path.exists(trac_path):
                log(f"VPN DPK: Tentando iniciar conexão direta via {trac_path} connectgui")
                try:
                    subprocess.Popen(
                        [trac_path, "connectgui"],
                        cwd=os.path.dirname(trac_path),
                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    )
                    
                    log("VPN DPK: Aguardando janela do Check Point ('Endpoint Connect')...")
                    window_found = False
                    for _ in range(15): # tenta por 7.5 segundos
                        time.sleep(0.5)
                        hwnd, title = _find_window_by_keywords(["Endpoint Connect"])
                        if hwnd:
                            log(f"VPN DPK: Janela encontrada: '{title}' (hwnd={hwnd}). Focando e enviando Enter.")
                            _focus_hwnd(hwnd)
                            time.sleep(0.3)
                            pyautogui.press("enter")
                            window_found = True
                            break
                            
                    if window_found:
                        log("VPN DPK: Comando de conexão enviado pela janela da GUI.")
                        finish(original_text, original_bg, "VPN DPK", "Comando de conexão enviado pela interface direta. Aguarde a abertura das páginas de autenticação.")
                        return
                except Exception as ex_direct:
                    log(f"VPN DPK: Falha na tentativa direta: {ex_direct}. Tentando via bandeja...")

            # Fallback: Tentativa via bandeja do sistema
            trigger_button.config(text="Abrindo VPN...", bg="#FBBF24")
            _open_checkpoint_if_needed(checkpoint_cfg)

            wait_seconds = checkpoint_cfg["wait_after_open_ms"] / 1000.0
            trigger_button.config(text=f"Aguardando {wait_seconds:.1f}s...", bg="#FBBF24")
            time.sleep(wait_seconds)

            trigger_button.config(text="Conectando pela bandeja...", bg="#10B981")
            connected = _connect_checkpoint_via_tray(checkpoint_cfg)
            if not connected:
                raise RuntimeError("Fluxo da bandeja não concluiu o clique em 'Ligar'.")
            log("VPN DPK: clique em 'Ligar' executado pela bandeja do sistema.")
            finish(original_text, original_bg, "VPN DPK", "Clique em 'Ligar' realizado. Aguarde a abertura das páginas de autenticação.")
        except Exception as e:
            log(f"VPN DPK: erro ao conectar: {e}")
            finish(original_text, original_bg, "VPN DPK", str(e), error=True)

    threading.Thread(target=task, daemon=True).start()


def _is_current_process_admin():
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _request_elevated_start_all():
    if getattr(sys, "frozen", False):
        executable = sys.executable
        params = ELEVATED_START_ARG
    else:
        executable = sys.executable
        script = os.path.abspath(__file__)
        params = subprocess.list2cmdline([script, ELEVATED_START_ARG])

    result = ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        executable,
        params,
        BASE_DIR,
        1,
    )
    if result <= 32:
        raise RuntimeError("Não foi possível solicitar elevação para iniciar os serviços.")


def _request_elevated_stop_all():
    if getattr(sys, "frozen", False):
        executable = sys.executable
        params = ELEVATED_STOP_ARG
    else:
        executable = sys.executable
        script = os.path.abspath(__file__)
        params = subprocess.list2cmdline([script, ELEVATED_STOP_ARG])

    result = ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        executable,
        params,
        BASE_DIR,
        1,
    )
    if result <= 32:
        raise RuntimeError("Não foi possível solicitar elevação para parar os serviços.")


def _run_protheus_services(action, services):
    if action == "start":
        iterator = services
        worker = _start_protheus_service
    else:
        iterator = list(reversed(services))
        worker = _stop_protheus_service

    results = []
    for service in iterator:
        _changed, message = worker(service)
        results.append(message)
        time.sleep(0.3)
    return results


def _start_protheus_service(service):
    service_name = service["name"]
    process_name = service["process_name"]
    exe_path = os.path.join(service["path"], service["exe"])

    if _is_process_running(process_name):
        log(f"{service_name}: processo {process_name} já está em execução.")
        return False, f"{service_name}: já estava em execução"

    if not os.path.isdir(service["path"]):
        raise FileNotFoundError(f"Pasta não encontrada: {service['path']}")

    if not os.path.exists(exe_path):
        raise FileNotFoundError(f"Executável não encontrado: {exe_path}")

    command = [exe_path, *service["args"]]
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP

    def _start_normal():
        subprocess.Popen(
            command,
            cwd=service["path"],
            shell=False,
            creationflags=flags,
        )

    def _start_elevated():
        params = subprocess.list2cmdline(service["args"]) if service["args"] else ""
        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            exe_path,
            params,
            service["path"],
            1,
        )
        if result <= 32:
            raise RuntimeError(f"Falha ao elevar processo ({result}).")

    should_force_admin = bool(service.get("run_as_admin"))
    started_elevated = False
    try:
        if should_force_admin and not _is_current_process_admin():
            _start_elevated()
            started_elevated = True
        else:
            _start_normal()
    except OSError as e:
        if getattr(e, "winerror", None) == 740:
            _start_elevated()
            started_elevated = True
        else:
            raise

    log(f"{service_name}: iniciado com comando {command}.")
    if started_elevated:
        return True, f"{service_name}: iniciado (com elevacao)"
    return True, f"{service_name}: iniciado"


def _stop_protheus_service(service, try_elevated=False):
    service_name = service["name"]
    process_name = service["process_name"]

    def attempt_stop():
        try:
            completed = subprocess.run(
                ["taskkill", "/F", "/IM", process_name, "/T"],
                capture_output=True,
                text=True,
                check=False,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception as e:
            raise RuntimeError(f"Falha ao encerrar {process_name}: {e}") from e

        if completed.returncode == 0:
            log(f"{service_name}: processo {process_name} encerrado com sucesso.")
            return True, f"{service_name}: encerrado"

        output = " ".join(
            part.strip() for part in [completed.stdout or "", completed.stderr or ""] if part.strip()
        )
        
        # Se acesso negado e não tentou elevação, tenta com elevação
        if "access is denied" in output.lower() and not try_elevated:
            log(f"{service_name}: acesso negado, solicitando elevação...")
            return None, output
        
        if "not found" in output.lower() or "não foi encontrado" in output.lower() or "no running instance" in output.lower():
            log(f"{service_name}: processo {process_name} não estava em execução.")
            return False, f"{service_name}: não estava em execução"

        raise RuntimeError(output or f"Falha ao encerrar {process_name}.")
    
    result, msg = attempt_stop()
    
    # Se recebeu acesso negado, tenta com elevação via ShellExecuteW
    if result is None and not try_elevated:
        try:
            log(f"{service_name}: tentando encerrar com privilégios elevados...")
            result = ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                "taskkill",
                f"/F /IM {process_name} /T",
                None,
                0,
            )
            if result <= 32:
                raise RuntimeError(f"Falha ao elevar taskkill ({result}).")
            time.sleep(0.5)
            
            # Verifica se o processo foi parado
            if not _is_process_running(process_name):
                log(f"{service_name}: processo {process_name} encerrado com elevação.")
                return True, f"{service_name}: encerrado (com elevação)"
            else:
                raise RuntimeError(f"Processo ainda está em execução após tentativa elevada.")
        except Exception as e:
            log(f"{service_name}: falha na elevação: {e}")
            raise RuntimeError(f"Falha ao encerrar {process_name} mesmo com elevação: {e}")
    
    return result, msg


def _set_buttons_state(root, state, keep_enabled=None):
    keep_enabled = set(keep_enabled or [])

    def _walk(widget):
        for child in widget.winfo_children():
            if isinstance(child, tk.Button) and child not in keep_enabled:
                child.config(state=state)
            _walk(child)

    _walk(root)


def _copy_rest_files():
    """
    Copia os arquivos custom.rpo e tttm120.rpo da pasta apo para a pasta apo/rest
    com sobrescrita.
    """
    source_dir = r"E:\totvs\ERP2501\apo"
    dest_dir = r"E:\totvs\ERP2501\apo\rest"
    
    files_to_copy = ["custom.rpo", "tttm120.rpo"]
    
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(f"Pasta de origem não encontrada: {source_dir}")
    
    if not os.path.isdir(dest_dir):
        raise FileNotFoundError(f"Pasta de destino não encontrada: {dest_dir}")
    
    results = []
    for filename in files_to_copy:
        source_file = os.path.join(source_dir, filename)
        dest_file = os.path.join(dest_dir, filename)
        
        if not os.path.exists(source_file):
            raise FileNotFoundError(f"Arquivo não encontrado: {source_file}")
        
        shutil.copy2(source_file, dest_file)
        log(f"Arquivo copiado: {source_file} -> {dest_file}")
        results.append(f"{filename}: copiado com sucesso")
    
    return results


def _update_rest_service(root, protheus_services, trigger_button):
    """
    Executa a rotina completa: parar REST -> copiar arquivos -> reiniciar REST
    """
    if not protheus_services:
        messagebox.showwarning(
            "Atualizar REST",
            "Nenhum serviço do Protheus foi configurado em config_v2.json.",
        )
        return
    
    # Encontrar o serviço REST
    rest_service = None
    for service in protheus_services:
        if "REST" in service["name"].upper():
            rest_service = service
            break
    
    if not rest_service:
        messagebox.showwarning(
            "Atualizar REST",
            "Serviço 'AppServer REST' não foi encontrado em config_v2.json.",
        )
        return
    
    original_text = trigger_button.cget("text")
    original_bg = trigger_button.cget("bg")
    _set_buttons_state(root, "disabled", keep_enabled={trigger_button})
    
    def finish_error(button_text, button_bg, title, summary):
        def _finish():
            trigger_button.config(text=button_text, bg=button_bg)
            _set_buttons_state(root, "normal")
            messagebox.showerror(title, summary)
        root.after(0, _finish)
    
    def finish_success(button_text, button_bg):
        def _finish():
            trigger_button.config(text=button_text, bg=button_bg)
            _set_buttons_state(root, "normal")
        root.after(0, _finish)
    
    def task():
        try:
            # Etapa 1: Parar o serviço REST
            trigger_button.config(text="Parando REST...", bg="#FBBF24")
            log("[ATUALIZA REST] Etapa 1: Parando serviço REST...")
            _changed, stop_msg = _stop_protheus_service(rest_service)
            log(f"[ATUALIZA REST] {stop_msg}")
            time.sleep(1.0)
            
            # Etapa 2: Copiar arquivos
            trigger_button.config(text="Copiando arquivos...", bg="#FBBF24")
            log("[ATUALIZA REST] Etapa 2: Copiando arquivos...")
            copy_results = _copy_rest_files()
            log(f"[ATUALIZA REST] Arquivos copiados: {copy_results}")
            time.sleep(0.5)
            
            # Etapa 3: Reiniciar o serviço REST
            trigger_button.config(text="Iniciando REST...", bg="#FBBF24")
            log("[ATUALIZA REST] Etapa 3: Iniciando serviço REST...")
            _changed, start_msg = _start_protheus_service(rest_service)
            log(f"[ATUALIZA REST] {start_msg}")
            
            log("[ATUALIZA REST] Operação concluída com sucesso!")
            finish_success(original_text, original_bg)
        except Exception as e:
            log(f"[ATUALIZA REST] Erro: {e}")
            finish_error(original_text, original_bg, "Atualizar REST", str(e))
    
    threading.Thread(target=task, daemon=True).start()


def _run_protheus_action(root, services, action, trigger_button):
    if not services:
        messagebox.showwarning(
            "Protheus",
            "Nenhum serviço do Protheus foi configurado em config_v2.json.",
        )
        return

    original_text = trigger_button.cget("text")
    original_bg = trigger_button.cget("bg")

    if action == "start":
        requires_admin = any(bool(s.get("run_as_admin")) for s in services)
        if requires_admin and not _is_current_process_admin():
            try:
                _request_elevated_start_all()
            except Exception as e:
                log(f"Falha ao solicitar elevação única: {e}")
                messagebox.showerror("Iniciar Protheus", str(e))
            return

    if action == "stop":
        requires_admin = any(bool(s.get("run_as_admin")) for s in services)
        if requires_admin and not _is_current_process_admin():
            try:
                _request_elevated_stop_all()
            except Exception as e:
                log(f"Falha ao solicitar elevação única para parada: {e}")
                messagebox.showerror("Parar Protheus", str(e))
            return

    _set_buttons_state(root, "disabled", keep_enabled={trigger_button})

    def finish(button_text, button_bg, title, summary, error=False):
        def _finish():
            trigger_button.config(text=button_text, bg=button_bg)
            _set_buttons_state(root, "normal")
            if error:
                messagebox.showerror(title, summary)
            else:
                messagebox.showinfo(title, summary)

        root.after(0, _finish)

    def task():
        try:
            if action == "start":
                trigger_button.config(text="Iniciando serviços...", bg="#FBBF24")
                title = "Iniciar Protheus"
            else:
                trigger_button.config(text="Parando serviços...", bg="#FBBF24")
                title = "Parar Protheus"

            results = _run_protheus_services(action, services)

            finish(original_text, original_bg, title, "\n".join(results) or "Operação concluída.")
        except Exception as e:
            log(f"Erro ao executar ação do Protheus ({action}): {e}")
            results = locals().get("results", [])
            details = "\n".join(results + [str(e)]) if results else str(e)
            finish(original_text, original_bg, "Protheus", details, error=True)

    threading.Thread(target=task, daemon=True).start()


def _open_forticlient_if_needed():
    if _focus_forticlient_window(log_not_found=True):
        return True

    exe = _resolve_forticlient_exe()
    if not exe:
        log("FortiClient válido não encontrado (faltando resources/app.asar).")
        return False

    try:
        log(f"Abrindo FortiClient em: {exe}")
        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen(
            [exe],
            cwd=os.path.dirname(exe),
            shell=False,
            creationflags=flags
        )
    except Exception as e:
        log(f"Falha ao abrir FortiClient: {e}")
        return False

    for _ in range(60):  # ~30s
        time.sleep(0.5)

        hwnd_pid, title_pid = _find_window_by_pid(proc.pid)
        if hwnd_pid:
            _focus_hwnd(hwnd_pid)
            log(f"FortiClient focado por PID (hwnd={hwnd_pid}, title='{title_pid}').")
            return True

        if _focus_forticlient_window(log_not_found=False):
            return True

    forti_titles = [t for _, t in _iter_visible_windows() if "forti" in t.lower()]
    log(f"Timeout aguardando janela do FortiClient. Títulos 'forti': {forti_titles}")
    return False
# ...existing code...


def on_button_click(btn, user, senha, btn_desc, tempo_espera_ms, root, tab_count=0, enter_count=0):
    original_text = btn.cget("text")
    original_bg = btn.cget("bg")

    for child in btn.master.winfo_children():
        if isinstance(child, tk.Button):
            child.config(state="disabled")

    def task():
        try:
            log(f"Clique: {btn_desc}")
            desc_up = btn_desc.upper()
            is_forticlient = "VPN HIDRO01" in desc_up

            if is_forticlient:
                btn.config(text="Abrindo/Focando FortiClient...", bg="#FBBF24")
                ok = _open_forticlient_if_needed()
                if ok:
                    time.sleep(1.0)
                else:
                    time.sleep(tempo_espera_ms / 1000.0)
            else:
                espera_segundos = tempo_espera_ms / 1000.0
                btn.config(text=f"Aguarde {espera_segundos:.1f}s... Clique lá!", bg="#FBBF24")
                time.sleep(espera_segundos)

            btn.config(text="Colando dados...", bg="#34D399")

            local_user = user
            local_senha = senha

            generated_document = False
            if "GERAR CNPJ" in desc_up:
                local_user = gerar_cnpj_valido()
                log(f"CNPJ gerado: {local_user}")
                generated_document = True
            elif "GERAR CPF" in desc_up:
                local_user = gerar_cpf_valido()
                log(f"CPF gerado: {local_user}")
                generated_document = True

            if is_forticlient:
                vpn_name = desc_up.replace("VPN", "").strip()
                _paste_vpn_fields(vpn_name, local_user, local_senha)
                log(f"VPN preenchida (2 TAB após nome): {vpn_name} / {local_user}")
            else:
                execute_action(
                    local_user,
                    local_senha,
                    root,
                    tab_after_last=generated_document,
                    post_tab_count=tab_count,
                    post_enter_count=enter_count,
                )

            log("Ação concluída.")
        except Exception as e:
            log(f"Erro: {e}")
        finally:
            btn.config(text=original_text, bg=original_bg)
            for child in btn.master.winfo_children():
                if isinstance(child, tk.Button):
                    child.config(state="normal")

    threading.Thread(target=task, daemon=True).start()


def main():
    tempo_espera_ms, logins, protheus_services = read_config()

    root = tk.Tk()
    root.title("Facilitador de Acesso")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    window_w = 420
    window_h = min(screen_h - 80, 900)
    x = max((screen_w - window_w) // 2, 0)
    y = 20

    root.geometry(f"{window_w}x{window_h}+{x}+{y}")
    root.minsize(360, 400)
    root.configure(bg="#F3F4F6")
    root.attributes("-topmost", True)

    lbl_title = tk.Label(root, text="Acesso Rápido", font=("Segoe UI", 16, "bold"), bg="#F3F4F6", fg="#111827")
    lbl_title.pack(pady=(10, 4))

    lbl_inst = tk.Label(
        root,
        text="Ao clicar no botão, você terá o tempo configurado para focar\n(clicar) no campo de texto onde os dados serão colados.",
        font=("Segoe UI", 10),
        bg="#F3F4F6",
        fg="#4B5563",
    )
    lbl_inst.pack(pady=(0, 4))

    protheus_frame = tk.LabelFrame(
        root,
        text="Ambiente Protheus",
        font=("Segoe UI", 10, "bold"),
        bg="#F3F4F6",
        fg="#1F2937",
        padx=10,
        pady=8,
    )
    protheus_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

    protheus_hint = tk.Label(
        protheus_frame,
        text="Use os caminhos configurados em config_v2.json para iniciar ou parar todos os serviços.",
        font=("Segoe UI", 9),
        bg="#F3F4F6",
        fg="#6B7280",
    )
    protheus_hint.pack(anchor="w", pady=(0, 6))

    protheus_buttons = tk.Frame(protheus_frame, bg="#F3F4F6")
    protheus_buttons.pack(fill=tk.X)

    btn_start_protheus = tk.Button(
        protheus_buttons,
        text="Iniciar tudo",
        font=("Segoe UI", 10, "bold"),
        bg="#10B981",
        fg="#FFFFFF",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#059669",
        activeforeground="#FFFFFF",
        pady=6,
    )
    btn_start_protheus.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

    btn_stop_protheus = tk.Button(
        protheus_buttons,
        text="Parar tudo",
        font=("Segoe UI", 10, "bold"),
        bg="#EF4444",
        fg="#FFFFFF",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#DC2626",
        activeforeground="#FFFFFF",
        pady=6,
    )
    btn_stop_protheus.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

    btn_start_protheus.configure(
        command=lambda: _run_protheus_action(root, protheus_services, "start", btn_start_protheus)
    )
    btn_stop_protheus.configure(
        command=lambda: _run_protheus_action(root, protheus_services, "stop", btn_stop_protheus)
    )
    
    btn_update_rest = tk.Button(
        protheus_buttons,
        text="Atu REST",
        font=("Segoe UI", 10, "bold"),
        bg="#F59E0B",
        fg="#FFFFFF",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#D97706",
        activeforeground="#FFFFFF",
        pady=6,
    )
    btn_update_rest.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))
    
    btn_update_rest.configure(
        command=lambda: _update_rest_service(root, protheus_services, btn_update_rest)
    )



    log_frame = tk.Frame(root, bg="#F3F4F6")
    log_frame.pack(pady=(0, 6))

    tk.Button(
        log_frame,
        text="📄 Abrir log",
        command=abrir_log,
        font=("Segoe UI", 9, "bold"),
        bg="#E5E7EB",
        fg="#374151",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#D1D5DB",
        padx=10,
        pady=4,
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        log_frame,
        text="🧹 Limpar log",
        command=limpar_log,
        font=("Segoe UI", 9, "bold"),
        bg="#E5E7EB",
        fg="#374151",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#D1D5DB",
        padx=10,
        pady=4,
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        log_frame,
        text="🔄 Reiniciar",
        command=lambda: _restart_app(root),
        font=("Segoe UI", 9, "bold"),
        bg="#E5E7EB",
        fg="#374151",
        relief=tk.FLAT,
        bd=0,
        cursor="hand2",
        activebackground="#D1D5DB",
        padx=10,
        pady=4,
    ).pack(side=tk.LEFT, padx=5)

    container = tk.Frame(root, bg="#F3F4F6")
    container.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

    canvas = tk.Canvas(container, bg="#F3F4F6", highlightthickness=0)
    scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
    frame_btns = tk.Frame(canvas, bg="#F3F4F6")

    frame_btns.bind(
        "<Configure>",
        lambda _e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    frame_btns_window = canvas.create_window((0, 0), window=frame_btns, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # Ajusta largura interna para os botoes ocuparem toda a area visivel.
    canvas.bind(
        "<Configure>",
        lambda e: canvas.itemconfigure(frame_btns_window, width=e.width)
    )

    def _on_mousewheel(event):
        delta = -1 * (event.delta // 120) if event.delta else 0
        if delta:
            canvas.yview_scroll(delta, "units")

    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    for item in logins:
        cod = str(item.get("cod", "")).strip()
        desc = str(item.get("descricao", "")).strip()
        user = str(item.get("user", "")).strip()
        senha = str(item.get("senha", "")).strip()
        tab_count = int(item.get("tab", 0) or 0)
        enter_count = int(item.get("enter", 0) or 0)

        text = f"{cod.zfill(2)} - {desc}"

        b = tk.Button(
            frame_btns,
            text=text,
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#1F2937",
            relief=tk.FLAT,
            bd=0,
            activebackground="#F9FAFB",
            cursor="hand2",
            pady=8,
        )
        b.configure(
            command=lambda btn=b, u=user, s=senha, d=desc, t=tab_count, e=enter_count: on_button_click(
                btn,
                u,
                s,
                d,
                tempo_espera_ms,
                root,
                tab_count=t,
                enter_count=e,
            )
        )
        b.pack(fill=tk.X, pady=3)

    root.mainloop()


if __name__ == "__main__":
    if ELEVATED_START_ARG in sys.argv:
        try:
            _tempo_espera_ms, _logins, _services = read_config()
            _run_protheus_services("start", _services)
        except Exception as e:
            log(f"Erro no modo elevado de inicialização: {e}")
        sys.exit(0)

    if ELEVATED_STOP_ARG in sys.argv:
        try:
            _tempo_espera_ms, _logins, _services = read_config()
            _run_protheus_services("stop", _services)
        except Exception as e:
            log(f"Erro no modo elevado de parada: {e}")
        sys.exit(0)

    main()