"""Run without Streamlit's optional email prompt; open the app once ready."""
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
URL = 'http://127.0.0.1:8501/'

def open_when_ready():
    deadline = time.monotonic()+45
    while time.monotonic()<deadline:
        try:
            with urllib.request.urlopen(URL+'_stcore/health',timeout=1) as reply:
                if reply.status==200:
                    webbrowser.open(URL)
                    return
        except (OSError,TimeoutError):
            pass
        time.sleep(0.5)

def main():
    threading.Thread(target=open_when_ready,daemon=True).start()
    print('Game Lab: '+URL,flush=True)
    try:
        return subprocess.call([sys.executable,'-m','streamlit','run','app.py',
            '--server.address','127.0.0.1','--server.port','8501',
            '--server.headless','true'],cwd=ROOT)
    except KeyboardInterrupt:
        return 130

if __name__=='__main__':
    raise SystemExit(main())
