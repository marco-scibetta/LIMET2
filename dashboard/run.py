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


def _check_deps():
    """Verifica che questo Python abbia i moduli necessari alla dashboard.

    Se mancano, spiega come installare le dipendenze ed esce. Evita l'errore
    criptico quando la dashboard parte con un Python senza le dipendenze del
    progetto (vedi `pip install -e .` in docs/SETUP.md).
    """
    missing = []
    for mod in ("uvicorn", "fastapi", "qdrant_client", "requests", "urllib3"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        print(
            "ERRORE: questo Python non ha i moduli necessari.\n"
            f"  Python usato: {sys.executable}\n"
            f"  mancanti: {', '.join(missing)}\n\n"
            "Installa le dipendenze del progetto:\n"
            "  py -m pip install -e ."
        )
        sys.exit(1)


def main():
    _check_deps()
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
