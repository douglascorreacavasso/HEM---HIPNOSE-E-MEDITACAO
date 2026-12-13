# -*- coding: utf-8 -*-
"""
foto_janela.py - fotografa a JANELA NATIVA do HIPNO·LAB (moldura do Windows +
conteudo) para conferencia, sem capturar o resto da tela do usuario.
Uso de desenvolvimento: AUTOHIPNOSE_FOTO=<pasta> [AUTOHIPNOSE_FOTO_PAGINAS=painel,doses,...]
"""
import os, time, threading, ctypes
from ctypes import wintypes


def _capturar_conteudo(win, caminho):
    """Conteudo pelo proprio WebView2 (CapturePreviewAsync)."""
    from System import Action
    from System.IO import MemoryStream, File
    from System.Threading.Tasks import Task
    from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat
    pronto = threading.Event()

    def acao():
        ms = MemoryStream()
        t = win.native.browser.webview.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, ms)

        def fim(_task):
            File.WriteAllBytes(caminho, ms.ToArray())
            pronto.set()
        t.ContinueWith(Action[Task](fim))
    win.native.Invoke(Action(acao))
    return pronto.wait(20)


def _moldura(hwnd, caminho_conteudo, caminho_final):
    """Moldura (titulo, icone, botoes) por PrintWindow + conteudo colado no lugar."""
    from PIL import Image
    u = ctypes.windll.user32
    g = ctypes.windll.gdi32
    r = wintypes.RECT(); u.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = u.GetWindowDC(hwnd); mem = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, w, h)
    g.SelectObject(mem, bmp); u.PrintWindow(hwnd, mem, 0)

    class BMI(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                    ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]
    bi = BMI(); bi.biSize = ctypes.sizeof(BMI); bi.biWidth = w; bi.biHeight = -h; bi.biPlanes = 1; bi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    moldura = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    g.DeleteObject(bmp); g.DeleteDC(mem); u.ReleaseDC(hwnd, hdc)
    p = wintypes.POINT(0, 0); u.ClientToScreen(hwnd, ctypes.byref(p))
    conteudo = Image.open(caminho_conteudo).convert("RGB")
    moldura.paste(conteudo, (p.x - r.left, p.y - r.top))
    moldura.save(caminho_final)


def _log(pasta, msg):
    with open(os.path.join(pasta, "_log.txt"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + str(msg) + chr(10))


def rodar(win, pasta, paginas):
    os.makedirs(pasta, exist_ok=True)
    _log(pasta, "inicio")
    time.sleep(6)
    try:
        hwnd = int(win.native.Handle.ToInt64())
    except Exception as e:
        _log(pasta, f"handle: {e!r}"); hwnd = None
    for i, pg in enumerate(paginas, 1):
        try:
            # passos extras (conferencia): "js:<codigo>", "espera:<s>", "foto:<nome>"
            if pg.startswith("js:"):
                win.evaluate_js(pg[3:]); time.sleep(1.0); continue
            if pg.startswith("espera:"):
                time.sleep(float(pg[7:])); continue
            if pg.startswith("foto:"):
                pg = pg[5:]
            else:
                win.evaluate_js(f"ir('{pg}')")
                time.sleep(3.0)
            tmp = os.path.join(pasta, f"_conteudo_{pg}.png")
            if _capturar_conteudo(win, tmp):
                if hwnd:
                    _moldura(hwnd, tmp, os.path.join(pasta, f"{i:02d}_{pg}.png"))
                    os.remove(tmp)
                _log(pasta, f"{pg}: ok")
            else:
                _log(pasta, f"{pg}: captura nao terminou")
        except Exception as e:
            import traceback
            _log(pasta, f"{pg}: {traceback.format_exc()}")
    try:
        _log(pasta, "emojis sem icone: " + str(win.evaluate_js("Array.from(window.HL_DESCONHECIDOS || []).join(' ')")))
    except Exception as e:
        _log(pasta, f"emojis: {e!r}")
    _log(pasta, "fim")
    win.destroy()
