"""Membuka GUI: jendela desktop (pywebview) atau browser. Server tetap di 127.0.0.1."""
import shutil
import subprocess
import threading
import webbrowser
from pathlib import Path

from .server import EKSTENSI_VIDEO, buat_server


class ApiJendela:
    """Fungsi yang bisa dipanggil JavaScript di jendela pywebview (window.pywebview.api.*)."""
    def __init__(self):
        self.jendela = None

    def pilih_video(self):
        import webview
        jenis = "Video (" + ";".join(f"*{e}" for e in sorted(EKSTENSI_VIDEO)) + ")"
        hasil = self.jendela.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False, file_types=(jenis,))
        return str(hasil[0]) if hasil else None


def _edge() -> str | None:
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if Path(p).exists():
            return p
    return shutil.which("msedge")


def buka(mode: str = "jendela", port: int | None = None):
    srv, url = buat_server(port)
    threading.Thread(target=srv.serve_forever, daemon=True, name="gui-http").start()
    print(f"Arahin Pulih GUI: {url}  (hanya bisa dibuka dari laptop ini)")
    print("Menutup GUI tidak menghentikan render yang sedang berjalan.")

    if mode == "server":
        pass
    elif mode == "jendela":
        try:
            import webview
            api = ApiJendela()
            api.jendela = webview.create_window("Arahin Pulih", url, js_api=api, width=1280, height=820,
                                                min_size=(900, 600), background_color="#E3E8E6")
            webview.start()
            srv.shutdown()
            return
        except Exception as e:
            print(f"Jendela desktop (pywebview) tidak bisa dibuka: {e}")
            edge = _edge()
            if edge:
                print("Membuka sebagai jendela aplikasi Edge.")
                subprocess.Popen([edge, f"--app={url}", "--window-size=1280,820"])
            else:
                webbrowser.open(url)
    else:
        webbrowser.open(url)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
