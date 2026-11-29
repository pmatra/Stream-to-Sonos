import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import stream_to_sonos as app


class Clock:
    def __init__(self):
        self.now = 0

    def wait(self, seconds):
        self.now += seconds


class MonitorTests(unittest.TestCase):
    uri = "http://127.0.0.1/stream.mp3"

    def setUp(self):
        self.clock = Clock()
        self.server = Mock()
        self.server.stopped.is_set.return_value = False
        self.server.stopped.wait.side_effect = self.clock.wait
        self.server.stream_activity.side_effect = lambda: (self.clock.now, True)
        self.transport = Mock()
        self.transport.GetMediaInfo.return_value = {"CurrentURI": self.uri}
        self.transport.GetTransportInfo.return_value = {"CurrentTransportState": "PLAYING"}
        self.status = Mock()

    def monitor(self):
        with patch.object(app.time, "monotonic", side_effect=lambda: self.clock.now):
            return app.monitor_cast(self.server, self.transport, (self.uri,), "One + Two", self.status)

    def test_http_connection_without_playback_never_reports_casting(self):
        self.transport.GetTransportInfo.return_value = {"CurrentTransportState": "TRANSITIONING"}
        with self.assertRaisesRegex(RuntimeError, "did not start playing"):
            self.monitor()
        self.status.assert_not_called()

    def test_playback_stop_ends_cast(self):
        self.transport.GetTransportInfo.side_effect = [
            {"CurrentTransportState": "PLAYING"}, {"CurrentTransportState": "STOPPED"},
        ]
        self.assertEqual(self.monitor(), ("Playback ended on Sonos", False))
        self.status.assert_called_once_with("Casting to One + Two", True)

    def test_http_disconnect_ends_cast(self):
        self.server.stream_activity.side_effect = lambda: (0, self.clock.now == 0)
        self.assertEqual(self.monitor(), ("Sonos stopped receiving audio", True))
        self.assertGreaterEqual(self.clock.now, app.SONOS_GRACE_SECONDS)

    def test_connection_loss_with_http_still_connected_ends_cast(self):
        def media(*_args, **_kwargs):
            if self.clock.now:
                raise OSError("speaker unreachable")
            return {"CurrentURI": self.uri}

        self.transport.GetMediaInfo.side_effect = media
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.monitor(), ("Sonos connection lost", False))

    def test_source_change_leaves_new_playback_alone(self):
        self.transport.GetMediaInfo.side_effect = [
            {"CurrentURI": self.uri}, {"CurrentURI": "http://other.example/stream"},
        ]
        self.assertEqual(self.monitor(), ("Playback changed on Sonos", False))

    def test_manual_stop_preserves_cleanup(self):
        self.server.stopped.is_set.side_effect = lambda: self.clock.now > 0
        self.assertEqual(self.monitor(), (None, True))


class SonosGroupTests(unittest.TestCase):
    def test_group_member_routes_to_coordinator(self):
        selected = Mock(uid="ROOM_ONE", player_name="Room One", is_visible=True)
        coordinator = Mock(player_name="Room Two", is_visible=True)
        bonded = Mock(is_visible=False)
        selected.group = SimpleNamespace(coordinator=coordinator, members={selected, coordinator, bonded})
        with patch("soco.SoCo", return_value=selected):
            self.assertEqual(app.find_player("ROOM_ONE", "Room One", "192.0.2.1"),
                             (coordinator, "Room One + Room Two"))
        self.assertFalse(bonded.method_calls)


class StartupTests(unittest.TestCase):
    def setUp(self):
        import startup
        self.startup = startup
        self.registry = Mock()
        self.values = {}
        self.registry.OpenKey.side_effect = lambda _, path: self.registry_key(path)
        self.registry.CreateKeyEx.side_effect = lambda _, path, *args: self.registry_key(path)
        self.registry.QueryValueEx.side_effect = self.query
        self.registry.SetValueEx.side_effect = lambda path, name, _, kind, value: self.values.update({(path, name): (value, kind)})
        self.registry.DeleteValue.side_effect = self.delete
        fake_registry = patch.object(startup, "winreg", self.registry)
        fake_registry.start()
        self.addCleanup(fake_registry.stop)
        self.exe = r"C:\Program Files\Stream to Sonos\Stream to Sonos.exe"

    def registry_key(self, path):
        context = Mock()
        context.__enter__ = Mock(return_value=path)
        context.__exit__ = Mock()
        return context

    def query(self, path, name):
        try:
            return self.values[path, name]
        except KeyError:
            raise FileNotFoundError from None

    def delete(self, path, name):
        self.query(path, name)
        del self.values[path, name]

    def test_first_launch_registers_quoted_command(self):
        self.assertTrue(self.startup.initialize_startup(self.exe))
        command = self.startup.read_value(self.startup.RUN_KEY, self.startup.RUN_NAME)
        self.assertEqual(command, f'"{self.exe}"')
        self.registry.SetValueEx.reset_mock()
        self.assertTrue(self.startup.initialize_startup(self.exe))
        self.registry.SetValueEx.assert_not_called()

    def test_opt_out_survives_next_launch_and_can_be_reenabled(self):
        self.startup.initialize_startup(self.exe)
        self.startup.set_startup(self.exe, False)
        self.assertFalse(self.startup.initialize_startup(self.exe))
        self.startup.set_startup(self.exe, True)
        self.assertTrue(self.startup.startup_enabled())


if __name__ == "__main__":
    unittest.main()
