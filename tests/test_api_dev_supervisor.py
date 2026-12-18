import socket

import pytest

from aether_api import dev_supervisor


def test_port_check_does_not_replace_an_existing_listener(monkeypatch):
    class OccupiedSocket:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def bind(self, address):
            assert address == ("127.0.0.1", 8000)
            raise OSError("port occupied")

    monkeypatch.setattr(socket, "socket", lambda *_args: OccupiedSocket())
    assert not dev_supervisor.api_port_available()


def test_supervisor_does_not_start_or_stop_existing_listener(monkeypatch):
    monkeypatch.setattr(dev_supervisor, "api_port_available", lambda: False)
    monkeypatch.setattr(dev_supervisor.subprocess, "Popen", lambda *_args: pytest.fail("unexpected API start"))
    monkeypatch.setattr(dev_supervisor.time, "sleep", lambda *_args: (_ for _ in ()).throw(KeyboardInterrupt()))
    dev_supervisor.main()


def test_supervisor_starts_and_stops_its_own_api(monkeypatch):
    class Child:
        returncode = None
        terminated = False

        def poll(self):
            return None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout=None):
            return 0

    child = Child()
    commands = []
    monkeypatch.setattr(dev_supervisor, "api_port_available", lambda: True)
    monkeypatch.setattr(dev_supervisor.subprocess, "Popen", lambda command: commands.append(command) or child)
    monkeypatch.setattr(dev_supervisor.time, "sleep", lambda *_args: (_ for _ in ()).throw(KeyboardInterrupt()))
    dev_supervisor.main()
    assert commands[0][-4:] == ["--host", "127.0.0.1", "--port", "8000"]
    assert child.terminated


def test_supervisor_restarts_a_failed_child(monkeypatch):
    class Child:
        returncode = 1

        def poll(self):
            return 1

    commands = []
    sleep_calls = []

    def sleep(_seconds):
        sleep_calls.append(True)
        if len(sleep_calls) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(dev_supervisor, "api_port_available", lambda: True)
    monkeypatch.setattr(dev_supervisor.subprocess, "Popen", lambda command: commands.append(command) or Child())
    monkeypatch.setattr(dev_supervisor.time, "sleep", sleep)
    dev_supervisor.main()
    assert len(commands) == 2