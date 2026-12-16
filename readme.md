
MyAirPlay
Stream desktop audio from a PipeWire/PulseAudio-compatible Linux machine to an iPhone running Safari.

The server creates a PipeWire null sink named myairplay, reads only its
myairplay.monitor source with parec, encodes PCM to Opus in an Ogg stream
with FFmpeg, and broadcasts the encoded bytes over Socket.IO. It does not
load module-loopback.
Requirements
- Linux with PipeWire and its PulseAudio compatibility layer (pipewire-pulse),
  or PulseAudio.
- pactl, parec (usually provided by pulseaudio-utils), and FFmpeg with
  libopus support.
- Python 3.10+.
- iPhone/iPad Safari. The browser needs network access to the host and to the
  Socket.IO/Opus decoder CDN URLs.
On Debian/Ubuntu, for example:
sudo apt update
sudo apt install pipewire pipewire-pulse pulseaudio-utils ffmpeg
Check that FFmpeg includes the encoder:
ffmpeg -hide_banner -encoders | grep libopus
Install
git clone https://github.com/YOUR-USERNAME/MyAirPlay.git
cd MyAirPlay
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
Run
python server.py
The server listens on 0.0.0.0:5000. Open http://127.0.0.1:5000 on the
Linux host to verify the page loads.

The app creates the null sink during startup. It exits with an error if a sink
named myairplay already exists, rather than silently taking ownership of a
sink it did not create. On normal SIGINT/SIGTERM shutdown it stops parec and
FFmpeg and unloads the module it created.
Route audio into MyAirPlay
Install/open pavucontrol (PulseAudio Volume Control), then:
1. Start MyAirPlay.
2. Open pavucontrol → Playback.
3. For the application you want to stream, change its output device to
   MyAirPlay.
4. Keep the application playing. Its audio is now available from the sink's
   monitor and is sent to connected iPhones.
You can also select MyAirPlay as the output device in the desktop sound
settings. Do not create a loopback connection.
Connect from iPhone
1. Find the Linux machine's LAN IP address (for example, hostname -I).
2. Connect the iPhone to the same Wi-Fi network.
3. In iPhone Safari, open http://LINUX-LAN-IP:5000.
4. Tap Tap to Start. The tap is required because iOS Safari restricts
   starting/resuming Web Audio without a user gesture.
5. Keep the page open. When connected, the page displays
   “Playing. Keep screen on.”
For a firewall using UFW:
sudo ufw allow 5000/tcp
For access from outside a trusted LAN, put the service behind HTTPS and add
authentication. This minimal LAN-oriented example has no authentication or
TLS; do not expose it directly to the public internet.
Audio format and implementation notes
- Capture: signed 16-bit little-endian PCM, 48 kHz, stereo.
- Encode: Opus, 64 kbit/s, 20 ms frames, Ogg container.
- Transport: Socket.IO binary messages. The browser reassembles Ogg pages,
  extracts Opus packets, decodes them with the WebAssembly opus-decoder
  package, then feeds PCM to an AudioWorklet.
- No pyogg dependency is required: Ogg demuxing is done in the browser.
Known limitations
- Expect roughly 100–300 ms end-to-end latency, depending on the host,
  Wi-Fi, browser buffering, and CPU load. This is not a hard guarantee.
- iOS Safari does not provide reliable true background playback for this
  Web Audio streaming design. Keep Safari in the foreground and the display
  awake; the Screen Wake Lock API is best-effort and may not be available.
- Bluetooth headphones/speakers add their own buffering delay.
- The server broadcasts one live stream to all connected clients. It does not
  provide per-client volume, authentication, or encryption.
- Safari/WebAssembly support and CDN availability can change. The page loads
  Socket.IO and the Opus decoder from public CDNs.
- The simple Ogg parser is designed for the single continuous FFmpeg Ogg
  logical stream used here. A network interruption may require refreshing the
  page to reset decoder/container state.
Troubleshooting
- pactl cannot connect: verify pipewire-pulse or PulseAudio is running
  for the same user that launches server.py.
- No MyAirPlay device in pavucontrol: check server logs and run
  pactl list short sinks.
- No audio: make sure the source application's Playback stream is routed
  to MyAirPlay, not your physical speakers.
- FFmpeg says Unknown encoder 'libopus': install an FFmpeg build with
  libopus enabled.
- iPhone cannot connect: use the host's LAN IP, confirm both devices are
  on the same network, and allow TCP port 5000 through the firewall.
