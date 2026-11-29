# Stream to Sonos

Stream Windows audio to a Sonos room from the notification area. The app sends
a live MP3 stream over your local network. It can use a Windows playback device
or a Windows recording input such as a virtual cable or interface loopback.

## Install

Download the Windows x64 installer from [Releases](https://github.com/pmatra/Stream-to-Sonos/releases).
Run it and open **Stream to Sonos** from the Start menu. Windows lists the app
under **Settings → Apps → Installed apps**. Stream to Sonos starts at
Windows sign-in. To change this, right-click the tray icon and toggle
**Start with Windows**. The tray opens at sign-in with casting idle.

Right-click the waveform by the clock. Open **Sonos rooms**, select a room,
choose the **Audio source**, and click **Cast to [room]**. Use **Refresh Sonos
rooms** if the room list has changed. Group rooms in the Sonos app, then choose **Refresh Sonos rooms** in the
tray. Under **Sonos rooms**, select the **Group** entry listing the member
rooms. Selecting a member room also casts to its current group. The tray
ends the cast if Sonos stops or the stream loses its connection. **Check for updates** opens the release
page when a newer version is available.

## Set up Ableton Live or another Windows DAW

### Install VB-CABLE

1. Download the Windows driver ZIP from the [official VB-Audio VB-CABLE page](https://vb-audio.com/Cable/).
2. Extract the entire ZIP. On 64-bit Windows, right-click `VBCABLE_Setup_x64.exe` and choose **Run as administrator**. Finish the installation and restart Windows. [VB-Audio installation manual](https://vb-audio.com/Cable/VBCABLE_ReferenceManual.pdf)
3. Open **Windows Settings → System → Sound**. Confirm that **CABLE Input** is listed under output devices and **CABLE Output** under input devices. Keep your speakers or headphones as the Windows default if you only want the DAW sent to Sonos.

### Route the DAW

- **Ableton Live** — Open **Settings → Audio** (called **Preferences → Audio** in some versions). Choose **MME/DirectX** as the driver type and **CABLE Input (VB-Audio Virtual Cable)** as the audio output device. Route the Main/Master track to **Ext. Out 1/2** and start playback. [Ableton audio setup](https://help.ableton.com/hc/en-us/articles/209071469-Optimizing-Windows-for-Audio)
- **Other DAWs** — Open the DAW's audio device settings. Select **MME/DirectX**, or **MME** or **DirectSound** if your DAW lists them separately. Set **CABLE Input** as the output device and route the master bus to its first stereo pair.

### Start casting

1. Put the PC and Sonos on the same local network. Open Stream to Sonos and right-click its waveform icon by the clock.
2. In **Audio source**, choose **Playback: CABLE Input (VB-Audio Virtual Cable)**.
3. Select a room under **Sonos rooms**, then click **Cast to [room]**. If Windows Firewall prompts, allow access on your trusted private network. Sonos buffering adds a delay, so monitor locally when timing matters.

If the cable is missing from the tray, choose **Refresh audio sources** after installing the driver. If Sonos is silent, check the **CABLE Output** input meter in Windows Sound settings while the DAW is playing. A moving meter confirms that the DAW is feeding the cable.

## Stream all audio from your Windows computer

1. In **Windows Settings → System → Sound → Output**, select your usual speakers or headphones. Apps that have their own output setting should use **Default** or the same device.
2. Right-click the Stream to Sonos tray icon and choose **Audio source → Default Windows playback**. To select a specific device instead, choose its **Playback** entry.
3. Select a Sonos room and click **Cast to [room]**. Play audio in a browser or another app to check the connection.

This captures the mix on the selected device, including media, system sounds, and notifications routed to it. Audio routed to a different device stays on that device. VB-CABLE is optional for this setup.

[Full setup and troubleshooting guide](Setup.txt)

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
