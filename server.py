#!/usr/bin/env python3
"""PipeWire monitor -> FFmpeg Opus/Ogg -> Socket.IO broadcast."""

from __future__ import annotations

import atexit
import logging
import os
import signal
import subprocess
import threading
import time
from typing import Optional

from flask import Flask, render_template
from flask_socketio import SocketIO

HOST = "0.0.0.0"
PORT = 5000
SINK_NAME = "myairplay"
SAMPLE_RATE = 48_000
CHANNELS = 2
READ_SIZE = 4096

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("myairplay")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-local-only")
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*",
                    logger=False, engineio_logger=False)

sink_module_id: Optional[str] = None
capture_proc: Optional[subprocess.Popen] = None
encoder_proc: Optional[subprocess.Popen] = None
pump_thread: Optional[threading.Thread] = None
stop_event = threading.Event()
cleanup_lock = threading.Lock()


@app.get("/")
def index():
    return render_template("index.html")


def run_checked(args: list[str]) -> str:
    result = subprocess.run(args, check=True, text=True, capture_output=True)
    return result.stdout.strip()


def create_null_sink() -> None:
    """Create only a null sink. Deliberately do not load module-loopback."""
    global sink_module_id

    existing = subprocess.run(
        ["pactl", "list", "short", "sinks"],
        check=True, text=True, capture_output=True,
    ).stdout
    if any(line.split("\t")[1:2] and line.split("\t")[1] == SINK_NAME
           for line in existing.splitlines()):
        raise RuntimeError(
            f"PipeWire/PulseAudio sink {SINK_NAME!r} already exists. "
            "Remove the stale sink with 'pactl unload-module <module-id>' "
            "or rename it before starting MyAirPlay."
        )

    output = run_checked([
        "pactl", "load-module", "module-null-sink",
        f"sink_name={SINK_NAME}",
        "sink_properties=device.description=MyAirPlay",
        "rate=48000",
        "channels=2",
    ])
    sink_module_id = output.strip()
    log.info("Created null sink %s (module %s)", SINK_NAME, sink_module_id)


def start_audio_pipeline() -> None:
    global capture_proc, encoder_proc, pump_thread

    create_null_sink()

    capture_cmd = [
        "parec",
        f"--device={SINK_NAME}.monitor",
        "--format=s16le",
        f"--rate={SAMPLE_RATE}",
        f"--channels={CHANNELS}",
        "--raw",
    ]
    encode_cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning",
        "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", str(CHANNELS),
