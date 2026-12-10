#!/usr/bin/env python3
"""LIMET — avvia la dashboard con un solo comando.

Se il frontend non è buildato, lo builda (npm install + npm run build).
Poi avvia il backend FastAPI che serve API + frontend su http://127.0.0.1:8787.

Uso:  python dashboard/run.py
"""
import os
import subprocess
import sys
import threading
import time
import webbrowser

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

FRONTEND = os.path.join(ROOT, "dashboard", "frontend")
DIST = os.path.join(FRONTEND, "dist")


def build_frontend():
    if os.path.isfile(os.path.join(DIST, "index.html")):
        return
    print("Frontend non buildato. Build in corso (npm install + npm run build)...")
    subprocess.run(["npm", "install"], cwd=FRONTEND, check=True)
    subprocess.run(["npm", "run", "build"], cwd=FRONTEND, check=True)
    print("Build completata.")


def _open_browser():
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8787")


def _port_in_use(port, host="127.0.0.1"):
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0


def _kill_port(port, host="127.0.0.1"):
    """Uccide il processo in ascolto su host:port (se presente)."""
    if sys.platform == "win32":
        ps = (
            "Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue "
            "| Select-Object -ExpandProperty OwningProcess -Unique "
            "| ForEach-Object {{ Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }}"
        ).format(port=port)
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    else:
        import signal

        out = subprocess.run(["lsof", "-ti", f"{host}:{port}"],
                             capture_output=True, text=True).stdout
        for pid in out.split():
            try:
                os.kill(int(pid), signal.SIGTERM)
            except Exception:
                pass


def _http_ok(url, timeout=2):
    import urllib.request

    try:
        urllib.request.urlopen(url, timeout=timeout)
        return True
    except Exception:
        return False


def _ensure_deps():
    """Installa le dipendenze del progetto se mancano (auto-bootstrap)."""
    missing = []
    for mod in ("uvicorn", "fastapi", "qdrant_client", "requests", "urllib3"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if not missing:
        return
    print(f"Dipendenze mancanti ({', '.join(missing)}). Installazione (pip install -e .)...")
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-e", "."],
        cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if r.returncode != 0:
        print("ERRORE installazione dipendenze:\n" + (r.stdout + r.stderr).strip()[-3000:])
        sys.exit(1)
    print("Dipendenze installate.")


def _ensure_qdrant():
    """Avvia Qdrant via docker se non è raggiungibile."""
    if _http_ok("http://localhost:6333/collections"):
        return
    print("Qdrant non attivo -> avvio via docker...")
    for cmd in (
        ["docker", "start", "qdrant"],
        ["docker", "run", "-d", "--name", "qdrant", "-p", "6333:6333", "qdrant/qdrant"],
    ):
        subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
        for _ in range(30):
            if _http_ok("http://localhost:6333/collections"):
                print("Qdrant attivo.")
                return
            time.sleep(1)
    print("AVVISO: Qdrant non avviabile. Controlla docker (docker start qdrant).")


def _ensure_ollama():
    """Verifica Ollama e il modello nomic-embed-text (Ollama è prerequisito)."""
    if not _http_ok("http://localhost:11434"):
        print("AVVISO: Ollama non attivo su :11434. Avvia `ollama serve`.")
        return
    r = subprocess.run(["ollama", "list"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if "nomic-embed-text" not in (r.stdout or ""):
        print("Modello nomic-embed-text assente -> pull...")
        subprocess.run(["ollama", "pull", "nomic-embed-text"],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
        print("Modello pronto.")


def main():
    _ensure_deps()
    _ensure_qdrant()
    _ensure_ollama()
    if _port_in_use(8787):
        print("Dashboard già attiva -> riavvio...")
        _kill_port(8787)
        for _ in range(20):
            if not _port_in_use(8787):
                break
            time.sleep(0.5)

    build_frontend()
    import uvicorn

    print("LIMET dashboard -> http://127.0.0.1:8787")
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run("dashboard.backend.server:app", host="127.0.0.1", port=8787)


if __name__ == "__main__":
    main()
