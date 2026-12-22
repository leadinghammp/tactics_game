"""Build worker for paint_rigby: keeps Python, its libraries and the Node renderer loaded between builds.

paint_build.py starts it in the background when it is not running; there is no need to run it by hand.  It stops on
`python -S paint_build.py stop`, or by itself after IDLE seconds without a build.

It opens no network port.  Requests and replies are small files in the .build folder next to this script, so only a
program that can already write your files can ask it for anything, and it only knows "build" and "stop".  Edits to the
art scripts and the character data are picked up on the next build.
"""
import importlib
import msvcrt
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOX = HERE / ".build"
IDLE = float(os.environ.get("PAINT_IDLE", 10 * 60))


def take_lock():
    """held for as long as this process lives, so a second worker leaves and a client can tell that one is running"""
    lock = open(BOX / "server.lock", "a+b")
    for _ in range(10):
        try:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            return lock
        except OSError:                                             # another worker, or a client looking
            time.sleep(0.02)
    sys.exit("a build worker is already running")


def main():
    BOX.mkdir(exist_ok=True)
    lock = take_lock()
    import paint_chars
    import paint_classes
    import paint_people
    import paint_rig
    import paint_motion
    import paint_rigby

    art = [HERE / n for n in ("paint_chars.py", "paint_classes.py", "paint_people.py", "paint_rig.py", "paint_motion.py", "paint_rigby.py")]
    node_script = HERE / "paint_rigby_render.mjs"

    def stamps(files):
        return [f.stat().st_mtime_ns for f in files]

    def reload_art():
        """each takes names from the one before it when it loads"""
        for module in (paint_chars, paint_classes, paint_people, paint_rig, paint_motion, paint_rigby):
            importlib.reload(module)

    renderer, seen, node_seen = paint_rigby.Renderer(), stamps(art), stamps([node_script])
    used = time.monotonic()
    while time.monotonic() - used < IDLE:
        waiting = [n for n in os.listdir(BOX) if n.startswith("ask-")]
        if not waiting:
            time.sleep(0.005)
            continue
        ask = BOX / waiting[0]
        want, *keys = ask.read_text().split()
        who = ask.name[4:]
        ask.unlink()
        stop = want == "stop"
        reply = "stopped"
        if want == "build":
            t = time.perf_counter()
            try:
                now = stamps(art)
                if now != seen:
                    reload_art()
                    seen = now
                if stamps([node_script]) != node_seen or renderer.node.poll() is not None:
                    renderer.node.kill()
                    renderer.node.wait()
                    renderer, node_seen = paint_rigby.Renderer(), stamps([node_script])
                paint_rigby.WARNINGS.clear()
                res = paint_rigby.build_all(keys, renderer)
                frames = sum(len(f) for clips in res.values() for f in clips.values())
                reply = f"built {len(res)} characters, {frames} frames in {time.perf_counter() - t:.3f} s"
                reply = "\n".join([reply, *paint_rigby.WARNINGS])
            except Exception:                                       # report it to the caller and stay up
                reply = "ERROR\n" + traceback.format_exc()
                renderer.node.kill()
                renderer.node.wait()
        (BOX / f"tmp-{who}").write_text(reply, encoding="utf-8")
        os.replace(BOX / f"tmp-{who}", BOX / f"reply-{who}")
        used = time.monotonic()
        if stop:
            break
    renderer.close()
    lock.close()


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
