"""Pool workers end when the process that started them is killed."""
import os
import signal
import subprocess
import sys
import time

CODE = """
import os, time
from robot.procs import pool
if __name__ == "__main__":
    ex = pool(1)
    print(ex.submit(os.getpid).result(), flush=True)
    time.sleep(60)
"""


def alive(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def test_workers_end_with_a_killed_parent(tmp_path):
    script = tmp_path / "parent.py"
    script.write_text(CODE)
    p = subprocess.Popen([sys.executable, str(script)], stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    worker = int(p.stdout.readline())
    assert alive(worker)
    p.send_signal(signal.SIGKILL)
    p.wait()
    end = time.time() + 15
    while alive(worker) and time.time() < end:
        time.sleep(0.2)
    assert not alive(worker)
