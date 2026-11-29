# Stream to Sonos assessment

## Scope

Reviewed the Windows tray app, the audio and Sonos discovery paths, the GitHub
update check, and distribution licensing. Playback on speakers and a full
installer/uninstaller cycle remain unverified.

| Priority | Finding | Effect |
| --- | --- | --- |
| High | The initial release omitted license texts and corresponding source materials for some bundled dependencies. | Version 1.0.1 added MIT and the license and source materials. The original release page provides a supplement for its original downloads. |
| Medium | Before 1.0.2, a disconnected Sonos player could leave the tray showing an active cast. | Version 1.0.2 checks both the HTTP stream and Sonos playback state. It ends the cast after a disconnect, playback stop, or source change. |
| Medium | Windows playback capture includes every app using the selected endpoint. Recording inputs can include microphones. | A dedicated endpoint such as VB-Audio Virtual Cable isolates DAW audio. |
| Medium | The bootloader, Python runtime, native libraries, and installer are shipped as binaries. The app and installer are unsigned. | Keep the build inputs under review and test clean Windows installs. Windows may show an unknown publisher. |
| Low | Sonos buffers the live stream, which adds playback delay. | Version 1.0.2 also casts to existing Sonos groups when you select a member room. |

The LAN audio listener binds to the local address used to reach the selected
speaker. It checks the speaker IP and uses a random session path. Audio travels
as plain HTTP over the LAN. The manual update check queries public GitHub
release metadata over HTTPS and opens the release page for a newer version.
