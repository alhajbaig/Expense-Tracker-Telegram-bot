import subprocess
import time
import sys
from datetime import datetime

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [Launcher] {message}", flush=True)

def main():
    log("Starting bot monitoring loop...")
    while True:
        log("Launching bot.py...")
        try:
            # sys.executable is the path to the current python binary (e.g. venv/Scripts/python.exe)
            # -u flag makes python output unbuffered so logs appear immediately
            process = subprocess.run([sys.executable, "-u", "bot.py"])
            log(f"bot.py stopped with exit code {process.returncode}")
        except KeyboardInterrupt:
            log("Launcher stopped by user (Ctrl+C).")
            break
        except Exception as e:
            log(f"Error executing bot.py: {e}")
        
        log("Restarting bot.py in 5 seconds... Press Ctrl+C to abort.")
        try:
            time.sleep(5)
        except KeyboardInterrupt:
            log("Launcher stopped by user (Ctrl+C).")
            break

if __name__ == "__main__":
    main()
