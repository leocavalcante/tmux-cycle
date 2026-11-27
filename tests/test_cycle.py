"""Exercise real key presses against a private tmux socket."""

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import time
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "tmux-cycle.tmux"


class CycleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="tmux-cycle-", dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.command = ["tmux", "-S", f"{temp.name}/socket", "-f", "/dev/null"]
        self.env = os.environ.copy()
        self.env.pop("TMUX", None)
        self.env.pop("TMUX_PANE", None)
        self.addCleanup(self.tmux, "kill-server", check=False)

    def tmux(self, *args, check=True):
        result = subprocess.run(
            [*self.command, *args], env=self.env, capture_output=True, text=True,
            timeout=5,
        )
        if check and result.returncode:
            self.fail(f"tmux {shlex.join(args)}: {result.stderr.strip()}")
        return result.stdout.strip()

    def session(self, name):
        return self.tmux(
            "new-session", "-d", "-P", "-F", "#{session_id}", "-s", name,
            "sleep", "60",
        )

    def window(self, session, index):
        self.tmux("new-window", "-d", "-t", f"{session}:{index}", "sleep", "60")

    def load_plugin(self):
        self.tmux("set-option", "-g", "prefix", "C-b")
        self.tmux("set-option", "-g", "repeat-time", "5000")
        self.tmux("run-shell", shlex.quote(str(PLUGIN)))

    def client(self, session):
        process = subprocess.Popen(
            [*self.command, "-C", "attach-session", "-t", session],
            env=self.env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        def stop():
            process.kill()
            process.communicate(timeout=5)

        self.addCleanup(stop)
        name = f"client-{process.pid}"
        self.assert_location(name, f"{session}:0")
        return name

    def assert_location(self, client, expected):
        deadline = time.monotonic() + 5
        while True:
            rows = self.tmux(
                "list-clients", "-F", "#{client_name} #{session_id}:#{window_index}",
            )
            actual = dict(row.split() for row in rows.splitlines()).get(client)
            if actual == expected:
                return
            if time.monotonic() >= deadline:
                self.assertEqual(actual, expected)
            time.sleep(0.02)

    def press(self, client, *keys):
        self.tmux("send-keys", "-K", "-c", client, *keys)

    def test_repeats_and_wraps_across_sessions(self):
        last = self.session("work $, #")
        first = self.session("another session")
        middle = self.session("one window")
        self.window(first, 7)
        self.window(last, 3)
        self.window(last, 10)
        self.load_plugin()
        client = self.client(first)
        other = self.client(last)
        # The destination remembers a different window, but forward lands at 0.
        self.tmux("select-window", "-t", f"{last}:10")
        order = [
            f"{first}:0", f"{first}:7", f"{middle}:0",
            f"{last}:0", f"{last}:3", f"{last}:10",
        ]

        self.press(client, "C-b")
        for expected in order[1:] + order[:1]:
            self.press(client, "N")
            self.assert_location(client, expected)
        # Change direction without re-entering the prefix, including at wrap.
        for expected in reversed(order):
            self.press(client, "P")
            self.assert_location(client, expected)

        # The other client was not switched out of its session.
        self.assert_location(other, f"{last}:0")

    def test_wraps_with_one_session(self):
        only = self.session("only")
        self.load_plugin()
        client = self.client(only)
        self.press(client, "C-b", "N")
        self.assert_location(client, f"{only}:0")
        self.window(only, 8)
        self.press(client, "P")
        self.assert_location(client, f"{only}:8")
        self.press(client, "N")
        self.assert_location(client, f"{only}:0")
        self.press(client, "P")
        self.assert_location(client, f"{only}:8")
        self.press(client, "N")
        self.assert_location(client, f"{only}:0")

    def test_custom_keys(self):
        first = self.session("first")
        second = self.session("second")
        self.tmux("set-option", "-g", "@tmux-cycle-next-key", "F6")
        self.tmux("set-option", "-g", "@tmux-cycle-prev-key", "F5")
        self.load_plugin()
        client = self.client(first)
        self.press(client, "C-b", "F6")
        self.assert_location(client, f"{second}:0")
        self.press(client, "F5")
        self.assert_location(client, f"{first}:0")
