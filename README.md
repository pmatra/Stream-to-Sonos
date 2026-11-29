# Stream to Sonos

Stream Windows audio to a Sonos room from the notification area. The app sends
a live MP3 stream over your local network. It can use a Windows playback device
or a Windows recording input such as a virtual cable or interface loopback.

## Install

Download the Windows x64 installer from [Releases](https://github.com/pmatra/Stream-to-Sonos/releases).
Run it and open **Stream to Sonos** from the Start menu. Windows lists the app
under **Settings → Apps → Installed apps**.

Right-click the waveform by the clock. Open **Sonos rooms**, select a room,
choose the **Audio source**, and click **Cast to [room]**. Use **Refresh Sonos
rooms** if the room list has changed. To cast to a Sonos group, select any
room in that group. Manage group membership in the Sonos app. The tray
ends the cast if Sonos stops or the stream loses its connection. **Check for updates** opens the release
page when a newer version is available.

[Setup and troubleshooting](Setup.txt), including Ableton Live routing.

## Build on Windows

Use 64-bit Python 3.12 and Inno Setup 7 (with ISCC on PATH).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-release.txt
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

The installer and portable archive are written to the build output directory.
Run `python stream_to_sonos.py` to launch directly from source after installing
the runtime requirements.

## Licensing

The original application source is [MIT licensed](LICENSE). The
[third-party notices](THIRD_PARTY_NOTICES.md) describe the terms and source
availability for libraries shipped with the Windows packages.
See the [application assessment](ASSESSMENT.md) for the review findings.
