"""Run with python -m tests.smoke. Uses a disposable database and free port."""

import os
from playwright.sync_api import sync_playwright

import tempfile
import socket
import threading
import time
import uvicorn
from contextlib import contextmanager


@contextmanager
def demo():
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        os.environ["GROVE_DB"] = os.path.join(folder, "demo.sqlite3")
        for key in ("CHAT_MODEL", "EMBED_MODEL"):
            os.environ.pop(key, None)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config("main:app", log_level="warning"))
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError("Startup timeout")
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            worker.join(5)


with demo() as url, sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME"))
    t = b.new_page()
    t.set_default_timeout(8000)
    t.goto(url)
    t.get_by_text("Recommend courses", exact=False).click()
    t.get_by_text("+ Add to plan").first.click()
    t.get_by_text("My plan · 1").wait_for()
    t.reload()
    t.get_by_role("button", name="My plan · 1").click()
    t.get_by_text("Remove from plan").click()
    t.get_by_role("button", name="My plan · 0").wait_for()
    t.get_by_role("button", name="Assistant").click()
    t.set_viewport_size({"width": 375, "height": 800})
    t.get_by_text("When can I work from home?").click()
    t.locator("summary").first.wait_for()
    assert "H03" in t.locator("summary").first.inner_text()
    assert t.evaluate("document.body.scrollWidth") <= 375
    t.get_by_role("button", name="Handbook").click()
    t.get_by_label("Filter handbook").fill("loaner")
    assert t.locator("summary").count() == 1
    t.select_option("#profile", "dev")
    t.get_by_text("Welcome, Dev.").wait_for()
    t.get_by_text("Build learning path").click()
    t.get_by_text("+ Add to plan").first.click()
    t.on("dialog", lambda d: d.accept())
    t.get_by_text("Mark complete").click()
    t.get_by_text("Completion recorded.", exact=False).wait_for()
    t.reload()
    t.get_by_text("Welcome, Dev.").wait_for()
    t.get_by_text("Skill coverage · 2/4").wait_for()
    t.select_option("#profile", "mira")
    t.get_by_text("Welcome, Mira.").wait_for()
    b.close()
    print("Browser checks passed")
