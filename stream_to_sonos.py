import argparse
import ipaddress
import logging
import os
import queue
import socket
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TITLE = "Stream to Sonos"
VERSION = "1.0.5"
GITHUB_REPO = "pmatra/Stream-to-Sonos"
SONOS_POLL_SECONDS = 2
SONOS_GRACE_SECONDS = 10
DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "StreamToSonos"


class AudioServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, host, allowed, stopped):
        self.allowed = allowed
        self.stopped = stopped
        self.path = f"/{uuid.uuid4().hex}/stream.mp3"
        self.listeners = set()
        self.lock = threading.Lock()
        self.last_write = None
        super().__init__((host, 0), StreamHandler)

    def stream_activity(self):
        with self.lock:
            return self.last_write, bool(self.listeners)

    def publish(self, data):
        with self.lock:
            for listener in self.listeners:
                try:
                    listener.put_nowait(data)
                except queue.Full:
                    try:
                        listener.get_nowait()
                    except queue.Empty:
                        pass
                    listener.put_nowait(data)


class StreamHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def do_HEAD(self):
        self.respond(False)

    def do_GET(self):
        self.respond(True)

    def respond(self, stream):
        if self.path != self.server.path or self.client_address[0] not in self.server.allowed:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not stream:
            return
        listener = queue.Queue(maxsize=40)
        with self.server.lock:
            self.server.listeners.add(listener)
        try:
            while not self.server.stopped.is_set():
                try:
                    data = listener.get(timeout=0.5)
                except queue.Empty:
                    continue
                self.wfile.write(data)
                with self.server.lock:
                    self.server.last_write = time.monotonic()
        except OSError:
            pass
        finally:
            with self.server.lock:
                self.server.listeners.remove(listener)

    def log_message(self, *_args):
        pass


def group_destination(group):
    members = sorted(
        (member for member in group.members if member.is_visible),
        key=lambda member: (member.player_name.casefold(), member.uid),
    )
    if len(members) < 2:
        return None
    key = "group:" + "+".join(sorted(member.uid for member in members))
    name = "Group: " + " + ".join(member.player_name for member in members)
    return key, name, group.coordinator.ip_address


def discover_rooms():
    import soco

    players = soco.discover(timeout=4) or ()
    if not players:
        return []
    seed = next(iter(players))
    seed.zone_group_state.clear_cache()
    groups = seed.all_groups
    if groups:
        players = {member for group in groups for member in group.members}
    destinations = [(player.uid, player.player_name, player.ip_address)
                    for player in players if player.is_visible]
    for group in groups:
        destination = group_destination(group)
        if destination:
            destinations.append(destination)
    return sorted(destinations, key=lambda room: (room[1].casefold(), room[2]))


def find_player(room_uid, room_name, address):
    import soco

    if room_uid and room_uid.startswith("group:"):
        for uid, name, coordinator_ip in discover_rooms():
            if uid == room_uid:
                return soco.SoCo(coordinator_ip), name.removeprefix("Group: ")
        raise RuntimeError("This Sonos group has changed. Refresh the room list and select its current entry.")

    player = soco.SoCo(str(ipaddress.IPv4Address(address)))
    try:
        if room_uid and player.uid != room_uid:
            raise RuntimeError("The room address has changed.")
        name = player.player_name
    except Exception:
        if not room_uid:
            raise
        matches = [room for room in discover_rooms() if room[0] == room_uid]
        if not matches:
            raise RuntimeError(f"Could not reach {room_name}. Refresh the room list and try again.") from None
        _, name, address = matches[0]
        player = soco.SoCo(address)
    if not player.is_visible:
        raise RuntimeError("Enter the address of the main player in the room.")
    group = player.group
    other_rooms = sorted(
        (member.player_name for member in group.members if member.is_visible and member != player),
        key=str.casefold,
    )
    return group.coordinator, " + ".join([name, *other_rooms])


def latest_update():
    import json
    import re
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    base = f"https://github.com/{GITHUB_REPO}/releases"
    request = Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
                      headers={"Accept": "application/vnd.github+json", "User-Agent": "Stream-to-Sonos"})
    try:
        with urlopen(request, timeout=8) as response:
            release = json.load(response)
    except HTTPError as exc:
        if exc.code == 404:
            raise RuntimeError("No published release was found on GitHub.") from None
        raise
    tag = release.get("tag_name", "")
    if not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise RuntimeError("GitHub returned an unsupported release version.")
    version = tag.removeprefix("v")
    newer = tuple(map(int, version.split("."))) > tuple(map(int, VERSION.split(".")))
    return version, f"{base}/tag/{tag}" if newer else None


def inputs(audio):
    loopbacks = list(audio.get_loopback_device_info_generator())
    loopback_ids = {entry["index"] for entry in loopbacks}
    from pyaudiowpatch import paWASAPI

    wasapi = audio.get_host_api_info_by_type(paWASAPI)["index"]
    physical = [entry for entry in audio.get_device_info_generator()
                if entry["hostApi"] == wasapi and entry["maxInputChannels"] > 0
                and entry["index"] not in loopback_ids]
    return loopbacks + physical


def audio_devices():
    import pyaudiowpatch as pa

    audio = pa.PyAudio()
    try:
        return inputs(audio)
    finally:
        audio.terminate()


def open_audio_source(audio, device, sample_format, channels, rate, frames):
    try:
        return audio.open(format=sample_format, channels=channels, rate=rate, input=True,
                          input_device_index=device["index"], frames_per_buffer=frames)
    except OSError as exc:
        name = device["name"].removesuffix(" [Loopback]")
        raise RuntimeError(
            f'Windows could not open "{name}" for capture ({exc}). '
            "Check that Windows can use this device, then choose Refresh audio sources "
            "and reselect it. For DAW playback through VB-CABLE, select MME/DirectX "
            "and CABLE Input in your DAW and Playback: CABLE Input in the tray."
        ) from exc


def dispatch_tray_events(events, handler):
    while True:
        try:
            action, data = events.get_nowait()
        except queue.Empty:
            return
        try:
            handler(action, data)
        except Exception:
            logging.exception("Tray action failed: %s", action)


def capture(server, source, ready, errors):
    import array
    import lameenc
    import pyaudiowpatch as pa

    audio = None
    stream = None
    try:
        audio = pa.PyAudio()
        if source is None:
            device = audio.get_default_wasapi_loopback()
        else:
            matches = [device for device in inputs(audio)
                       if (device["name"], bool(device["isLoopbackDevice"])) == source]
            if len(matches) != 1:
                raise RuntimeError(
                    f'Windows audio source "{source[0]}" is missing or ambiguous. '
                    "Choose Refresh audio sources and select the current device."
                )
            device = matches[0]
        channels = min(2, int(device["maxInputChannels"]))
        rate = int(device["defaultSampleRate"])
        frames = max(1, rate // 50)
        stream = open_audio_source(audio, device, pa.paInt16, channels, rate, frames)
        encoder = lameenc.Encoder()
        encoder.set_in_sample_rate(rate)
        encoder.set_out_sample_rate(48000)
        encoder.set_channels(2)
        encoder.set_bit_rate(192)
        encoder.set_quality(3)
        ready.set()
        deadline = time.monotonic()
        silence = bytes(frames * 4)
        while not server.stopped.is_set():
            if stream.get_read_available() >= frames:
                pcm = stream.read(frames, exception_on_overflow=False)
                if channels == 1:
                    mono = array.array("h", pcm)
                    stereo = array.array("h", [0]) * (len(mono) * 2)
                    stereo[::2] = mono
                    stereo[1::2] = mono
                    pcm = stereo.tobytes()
            else:
                pcm = silence
            data = encoder.encode(pcm)
            if data:
                server.publish(data)
            deadline = max(deadline + frames / rate, time.monotonic())
            server.stopped.wait(max(0, deadline - time.monotonic()))
    except Exception as exc:
        errors.append(exc)
        ready.set()
        server.stopped.set()
    finally:
        if stream is not None:
            stream.close()
        if audio is not None:
            audio.terminate()


def monitor_cast(server, transport, stream_uris, room_name, status):
    deadline = time.monotonic() + 12
    healthy_at = None
    while not server.stopped.is_set():
        last_write, listening = server.stream_activity()
        now = time.monotonic()
        if healthy_at is None and now >= deadline:
            raise RuntimeError("Sonos did not start playing the stream. Check Windows Firewall and the local network.")
        if healthy_at is not None and now - last_write >= SONOS_GRACE_SECONDS:
            return "Sonos stopped receiving audio", True

        if listening and last_write is not None:
            try:
                args = [("InstanceID", 0)]
                media = transport.GetMediaInfo(args, timeout=2)
                state = transport.GetTransportInfo(args, timeout=2)["CurrentTransportState"]
            except Exception:
                if healthy_at is not None and now - healthy_at >= SONOS_GRACE_SECONDS:
                    logging.exception("Lost contact with Sonos")
                    return "Sonos connection lost", False
            else:
                if server.stopped.is_set():
                    break
                if media["CurrentURI"] not in stream_uris:
                    if healthy_at is not None:
                        return "Playback changed on Sonos", False
                elif state == "PLAYING":
                    if healthy_at is None:
                        status(f"Casting to {room_name}", True)
                    healthy_at = time.monotonic()
                elif healthy_at is not None and state != "TRANSITIONING":
                    return "Playback ended on Sonos", False

        if healthy_at is not None and now - healthy_at >= SONOS_GRACE_SECONDS:
            return "Sonos playback stopped responding", True
        server.stopped.wait(SONOS_POLL_SECONDS)
    return None, True


def cast(stopped, source, room, status):
    player, room_name = find_player(*room)
    if stopped.is_set():
        return
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect((player.ip_address, 1400))
        host = route.getsockname()[0]
    with AudioServer(host, {player.ip_address}, stopped) as server:
        serving = threading.Thread(target=server.serve_forever, daemon=True)
        serving.start()
        ready = threading.Event()
        errors = []
        audio = threading.Thread(target=capture, args=(server, source, ready, errors), daemon=True)
        audio.start()
        uri = f"http://{host}:{server.server_port}{server.path}"
        radio_uri = f"x-rincon-mp3radio:{uri[5:]}"
        attempted = False
        stop_player = True
        try:
            if not ready.wait(8):
                raise RuntimeError("Windows audio capture did not start.")
            if errors:
                raise errors[0]
            if stopped.is_set():
                return
            attempted = True
            player.play_uri(uri, title=TITLE, force_radio=True, timeout=5)
            ended, stop_player = monitor_cast(
                server, player.avTransport, (uri, radio_uri), room_name, status,
            )
            if errors:
                raise errors[0]
            return ended
        finally:
            stopped.set()
            server.shutdown()
            audio.join(timeout=3)
            if attempted and stop_player:
                try:
                    current = player.avTransport.GetMediaInfo([("InstanceID", 0)], timeout=3)
                    if current.get("CurrentURI") in (uri, radio_uri):
                        player.avTransport.Stop([("InstanceID", 0)], timeout=3)
                except Exception:
                    logging.exception("Could not clear the Sonos stream")


def run_tray(manual_ip):
    import json
    import webbrowser
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    import pystray
    from pystray._util import win32
    from PIL import Image, ImageDraw

    root = tk.Tk()
    root.withdraw()
    packaged = getattr(sys, "frozen", False)
    start_with_windows = False
    if packaged:
        from startup import initialize_startup, set_startup, startup_enabled

        try:
            start_with_windows = initialize_startup(sys.executable)
        except (OSError, ValueError):
            logging.exception("Windows startup registration failed")
    settings_file = DATA / "settings.json"
    try:
        settings = json.loads(settings_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        settings = {}
    manual_ip = manual_ip or settings.get("speaker_ip", "")
    chosen_uid = settings.get("room_uid")
    rooms = []
    scanning = False
    scanning_audio = False
    devices = []
    checking_update = False
    scan_label = "Looking for rooms..."
    source = tuple(settings["source"]) if settings.get("source") else None
    worker = None
    stopped = threading.Event()
    events = queue.SimpleQueue()
    exiting = False
    status_text = "Ready"
    icon_image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(icon_image)
    draw.rounded_rectangle((2, 2, 62, 62), radius=14, fill="#27375a")
    for x, height in [(15, 14), (24, 27), (33, 38), (42, 24), (51, 12)]:
        draw.line((x, 32 - height // 2, x, 32 + height // 2), fill="#a7eddb", width=4)

    def save():
        settings_file.write_text(json.dumps({"speaker_ip": manual_ip, "source": source, "room_uid": chosen_uid}), encoding="utf-8")

    def update(message, notify=False):
        nonlocal status_text
        status_text = message
        icon.title = f"{TITLE} | {message}"[:127]
        icon.update_menu()
        logging.info("%s", message)
        if notify:
            icon.notify(message, TITLE)

    def active():
        return worker is not None and worker.is_alive()

    def work(stop, chosen, room):
        try:
            reason = cast(stop, chosen, room, lambda *args: events.put(("status", args)))
            events.put(("finished", reason))
        except Exception as exc:
            logging.exception("Casting failed")
            events.put(("error", str(exc)))

    def selected_room():
        if manual_ip:
            return None, "manual Sonos room", manual_ip
        return next((room for room in rooms if room[0] == chosen_uid), None)

    def background(name, job):
        def invoke():
            try:
                events.put((name, (job(), None)))
            except Exception as exc:
                logging.exception("%s failed", name)
                events.put((name, (None, str(exc))))
        threading.Thread(target=invoke, daemon=True).start()

    def on_event(action, data):
        nonlocal source, manual_ip, worker, stopped, exiting
        nonlocal rooms, chosen_uid, scanning, scan_label, checking_update, start_with_windows
        nonlocal devices, scanning_audio
        if action == "start" and not active() and not exiting:
            room = selected_room()
            if room is None:
                messagebox.showinfo(TITLE, "Choose a Sonos room in the tray menu first.", parent=root)
                return
            stopped = threading.Event()
            worker = threading.Thread(target=work, args=(stopped, source, room), daemon=True)
            worker.start()
            update(f"Connecting to {room[1]}...")
        elif action == "stop" and active():
            stopped.set()
            update("Stopping...")
        elif action == "status" and not stopped.is_set():
            update(*data)
        elif action == "finished":
            worker.join()
            update(data or "Ready", notify=bool(data) and not exiting)
        elif action == "tray_error":
            messagebox.showerror(TITLE, data, parent=root)
            exiting = True
        elif action == "error":
            worker.join()
            update("Cast failed")
            if not exiting:
                messagebox.showerror(TITLE, data, parent=root)
        elif action == "scan" and not scanning:
            scanning = True
            scan_label = "Looking for rooms..."
            icon.update_menu()
            background("rooms", discover_rooms)
        elif action == "rooms":
            scanning = False
            result, error = data
            rooms = result or []
            scan_label = "Discovery failed" if error else "No rooms found"
            if not manual_ip and chosen_uid is None:
                preferred = next((room for room in rooms if room[1].casefold() == "living room"), None)
                if preferred or len(rooms) == 1:
                    chosen_uid = (preferred or rooms[0])[0]
            icon.update_menu()
        elif action == "room" and not active():
            chosen_uid = data
            manual_ip = ""
            save()
            icon.update_menu()
        elif action == "check_update" and not checking_update:
            checking_update = True
            icon.update_menu()
            background("update_result", latest_update)
        elif action == "update_result":
            checking_update = False
            icon.update_menu()
            result, error = data
            if error:
                messagebox.showerror(TITLE, f"Could not check for updates. {error}", parent=root)
            else:
                version, url = result
                if url and messagebox.askyesno(TITLE, f"Version {version} is available. Open the download page?", parent=root):
                    webbrowser.open(url)
                elif not url:
                    messagebox.showinfo(TITLE, f"Version {VERSION} is up to date.", parent=root)
        elif action == "scan_audio" and not scanning_audio and not active():
            scanning_audio = True
            icon.update_menu()
            background("audio_devices", audio_devices)
        elif action == "audio_devices":
            scanning_audio = False
            result, error = data
            if not error:
                devices = result
            icon.update_menu()
            if error and not exiting:
                messagebox.showerror(TITLE, f"Could not refresh audio sources. {error}", parent=root)
        elif action == "source" and not active():
            source = data
            save()
            icon.update_menu()
        elif action == "ip" and not active():
            value = simpledialog.askstring(TITLE, "Enter a Sonos room IPv4 address. Leave blank to use the room list.",
                                           initialvalue=manual_ip, parent=root)
            if value is not None:
                try:
                    manual_ip = str(ipaddress.IPv4Address(value.strip())) if value.strip() else ""
                    save()
                    icon.update_menu()
                except ValueError:
                    messagebox.showerror(TITLE, "Enter a valid IPv4 address.", parent=root)
        elif action == "startup" and packaged:
            try:
                enabled = not startup_enabled()
                set_startup(sys.executable, enabled)
                start_with_windows = enabled
            except (OSError, ValueError) as exc:
                logging.exception("Could not change Windows startup")
                messagebox.showerror(TITLE, f"Could not change Windows startup. {exc}", parent=root)
            icon.update_menu()
        elif action == "help":
            base = Path(sys.executable if getattr(sys, "frozen", False) else __file__)
            guide = base.with_name("Setup.txt")
            try:
                os.startfile(guide)
            except OSError:
                logging.warning("Could not open the local setup guide", exc_info=True)
                webbrowser.open(f"https://github.com/{GITHUB_REPO}/blob/main/Setup.txt")
        elif action == "exit":
            exiting = True
            stopped.set()

    def poll():
        dispatch_tray_events(events, on_event)
        if exiting and not active():
            icon.stop()
            root.destroy()
            return
        root.after(150, poll)

    def action(name, data=None):
        return lambda _icon, _item: events.put((name, data))

    item = pystray.MenuItem
    menu = pystray.Menu
    def source_item(device):
        key = (device["name"], bool(device["isLoopbackDevice"]))
        prefix = "Playback: " if key[1] else "Input: "
        return item(prefix + key[0].removesuffix(" [Loopback]"), action("source", key),
                    checked=lambda _: source == key, radio=True)

    def source_menu():
        yield item("Default Windows playback", action("source"),
                   checked=lambda _: source is None, radio=True)
        yield from (source_item(device) for device in devices)
    def room_menu():
        names = [room[1].casefold() for room in rooms]
        for uid, name, address in rooms:
            label = f"{name} ({address})" if names.count(name.casefold()) > 1 else name
            yield item(label, action("room", uid), radio=True,
                       checked=lambda _, key=uid: not manual_ip and chosen_uid == key)
        if not rooms:
            yield item(scan_label, lambda: None, enabled=False)

    def cast_label(_):
        room = selected_room()
        return f"Cast to {room[1]}" if room else "Cast"

    class WindowsTrayIcon(pystray.Icon):
        def _create_window(self, atom):
            # The tray runs as the desktop user and needs no elevated message filter.
            return win32.CreateWindowEx(
                0, atom, None, win32.WS_POPUP, 0, 0, 0, 0,
                0, None, win32.GetModuleHandle(None), None,
            )

    icon = WindowsTrayIcon("StreamToSonos", icon_image, TITLE, menu(
        item(lambda _: status_text, lambda: None, enabled=False),
        item(cast_label, action("start"), enabled=lambda _: not active() and selected_room() is not None, default=True),
        item("Stop casting", action("stop"), enabled=lambda _: active() and not stopped.is_set()),
        menu.SEPARATOR,
        item("Sonos rooms", menu(room_menu), enabled=lambda _: not active()),
        item("Refresh Sonos rooms", action("scan"), enabled=lambda _: not scanning),
        item("Audio source", menu(source_menu), enabled=lambda _: not active()),
        item(lambda _: "Refreshing audio sources..." if scanning_audio else "Refresh audio sources",
             action("scan_audio"), enabled=lambda _: not active() and not scanning_audio),
        item("Sonos IP address...", action("ip"), enabled=lambda _: not active()),
        item("Start with Windows", action("startup"), checked=lambda _: start_with_windows,
             visible=lambda _: packaged),
        item("Setup guide", action("help")),
        menu.SEPARATOR,
        item(f"Version {VERSION}", lambda: None, enabled=False),
        item(lambda _: "Checking for updates..." if checking_update else "Check for updates...",
             action("check_update"), enabled=lambda _: not checking_update),
        item("Exit", action("exit")),
    ))
    def show_icon(tray):
        try:
            tray.visible = True
            logging.info("Tray icon ready")
            events.put(("scan", None))
            events.put(("scan_audio", None))
        except Exception as exc:
            logging.exception("Could not show the Windows tray icon")
            events.put(("tray_error", str(exc)))

    def run_icon():
        try:
            icon.run(setup=show_icon)
        except Exception as exc:
            logging.exception("Could not start the Windows tray")
            events.put(("tray_error", str(exc)))

    threading.Thread(target=run_icon, daemon=True).start()
    root.after(150, poll)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--speaker-ip")
    args = parser.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=DATA / "cast.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    import ctypes

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("StreamToSonos.Tray")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create_mutex = kernel.CreateMutexW
    create_mutex.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    create_mutex.restype = ctypes.c_void_p
    instance = create_mutex(None, False, "Local\\StreamToSonosTray")
    if instance and ctypes.get_last_error() == 183:
        return
    try:
        run_tray(args.speaker_ip)
    except Exception as exc:
        logging.exception("Tray startup failed")
        ctypes.windll.user32.MessageBoxW(None, str(exc), TITLE, 0x10)
        raise


if __name__ == "__main__":
    main()
