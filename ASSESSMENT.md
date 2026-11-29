# Stream to Sonos assessment

## Scope

Reviewed the Windows tray app, the audio and Sonos discovery paths, the GitHub
update check, and distribution licensing. Playback on speakers and a full
installer/uninstaller cycle remain unverified.

| Priority | Finding | Effect |
| --- | --- | --- |
| High | The initial release omitted license texts and corresponding source materials for some bundled dependencies. | The licensing release adds MIT for the original app, package and runtime notices, pinned build inputs, and third-party source archives. |
| Medium | The app confirms that a Sonos player connected to the HTTP stream, then waits for a manual stop. | A later speaker disconnect can leave the tray showing an active cast. It does not automatically reconnect. |
| Medium | Windows playback capture includes every app using the selected endpoint. Recording inputs can include microphones. | A dedicated endpoint such as VB-Audio Virtual Cable isolates DAW audio. |
| Medium | The bootloader, Python runtime, native libraries, and installer are shipped as binaries. The app and installer are unsigned. | Keep the build inputs under review and test clean Windows installs. Windows may show an unknown publisher. |
| Low | The app targets individual Sonos rooms and declines groups containing other visible rooms. | Speakers bonded within one home-theater or stereo room can stay bonded. Sonos buffering adds playback delay. |

The LAN audio listener binds to the local address used to reach the selected
speaker. It checks the speaker IP and uses a random session path. Audio travels
as plain HTTP over the LAN. The manual update check queries public GitHub
release metadata over HTTPS and opens the release page for a newer version.
