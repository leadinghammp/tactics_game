"""Build the painted sheets through the background worker (paint_server.py), starting it when it is not running.

    python -S paint_build.py [key ...] build those characters, or all (the first build of a session is slower:
                                       the worker has to start)
    python -S paint_build.py stop      end of a run of builds: shut the worker down

A forgotten worker stops by itself after 10 idle minutes.
"""
import msvcrt
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.join(HERE, ".build")


def running():
    """the worker holds a lock on server.lock for as long as it lives"""
    with open(os.path.join(BOX, "server.lock"), "a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return True
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        return False


def start():
    """in the background, with no window, its messages going to .build/server.log"""
    import subprocess
    with open(os.path.join(BOX, "server.log"), "w") as log:
        return subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "paint_server.py")], cwd=HERE, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    stop = sys.argv[1:] == ["stop"]
    os.makedirs(BOX, exist_ok=True)
    up = running()
    if stop and not up:
        return "no build worker is running"
    ask, answer = os.path.join(BOX, f"ask-{os.getpid()}"), os.path.join(BOX, f"reply-{os.getpid()}")
    if os.path.exists(answer):
        os.remove(answer)
    with open(ask.replace("ask-", "new-"), "w") as f:
        f.write("stop" if stop else " ".join(["build", *sys.argv[1:]]))
    os.replace(ask.replace("ask-", "new-"), ask)
    worker = None if up else start()
    began = looked = time.monotonic()
    while not os.path.exists(answer):
        time.sleep(0.002)
        now = time.monotonic()
        if now - looked > 0.5:
            looked = now
            gone = (worker is None or worker.poll() is not None) and not running()
            if gone or now - began > 600:
                if os.path.exists(ask):
                    os.remove(ask)
                return "ERROR\nthe build worker stopped or did not answer; see " + os.path.join(BOX, "server.log")
    with open(answer, encoding="utf-8") as f:
        reply = f.read()
    os.remove(answer)
    return reply


if __name__ == "__main__":
    reply = main()
    print(reply)
    sys.exit(reply.startswith("ERROR"))
