"""Recolor a G203 LightSync from dark blue to red as system load rises.

The 1-minute load average from ``/proc/loadavg`` is divided by the number
of CPUs. 0 is dark blue (``#000033``). 1, and anything above it, is red
(``#ff0000``). Hue moves from 240 degrees to 0, and value rises from
0.20 to 1 so idle stays dark.

Run ``python -m g203_led.loadmon``. A udev rule can start that command
when the mouse enumerates; see ``udev/99-g203-load-led.rules``.
"""

import os
import signal
import time

import usb.core

from g203_led import G203Error, LightSync


POLL_SECONDS = 1.0
WAKE_SECONDS = 0.2


def load_fraction(load1, ncpu):
    """Scale a 1-minute load average to the 0..1 spectrum position."""
    cores = ncpu if ncpu and ncpu > 0 else 1
    if load1 < 0:
        load1 = 0.0
    fraction = load1 / cores
    if fraction > 1.0:
        return 1.0
    return fraction


def spectrum(fraction):
    """Return ``RRGGBB`` for a load fraction in 0..1."""
    if fraction <= 0:
        return '000033'
    if fraction >= 1:
        return 'ff0000'
    hue = 240.0 * (1.0 - fraction)
    value = 0.2 + 0.8 * fraction
    red, green, blue = _hsv_to_rgb(hue, 1.0, value)
    return '{:02x}{:02x}{:02x}'.format(red, green, blue)


def read_load1():
    with open('/proc/loadavg', 'r') as fh:
        return float(fh.read().split()[0])


def run(session, stop, read_load=read_load1, ncpu=None, sleep=time.sleep,
        monotonic=time.monotonic):
    """Push a new solid color when the quantized spectrum sample changes.

    ``stop`` is a zero-argument callable. The loop samples about once a
    second and returns when ``stop`` is true. ``SIGTERM`` is noticed on
    the short waits between samples.
    """
    last = None
    while not stop():
        cores = ncpu if ncpu is not None else (os.cpu_count() or 1)
        load1 = read_load()
        color = spectrum(load_fraction(load1, cores))
        if color != last:
            session.set_solid(color)
            print('{:.2f}/{} {}'.format(load1, cores, color), flush=True)
            last = color
        deadline = monotonic() + POLL_SECONDS
        while not stop() and monotonic() < deadline:
            remaining = deadline - monotonic()
            sleep(min(WAKE_SECONDS, remaining if remaining > 0 else 0))


def main():
    flag = {'stop': False}

    def handle(signum, frame):
        flag['stop'] = True

    signal.signal(signal.SIGTERM, handle)
    signal.signal(signal.SIGINT, handle)
    try:
        with LightSync() as session:
            run(session, lambda: flag['stop'])
    except (G203Error, usb.core.USBError) as exc:
        print('Error: ' + str(exc))
        raise SystemExit(1)


def _hsv_to_rgb(hue, sat, val):
    hue = hue % 360.0
    chroma = val * sat
    side = chroma * (1.0 - abs((hue / 60.0) % 2.0 - 1.0))
    match = val - chroma
    sector = int(hue // 60.0) % 6
    if sector == 0:
        red, green, blue = chroma, side, 0.0
    elif sector == 1:
        red, green, blue = side, chroma, 0.0
    elif sector == 2:
        red, green, blue = 0.0, chroma, side
    elif sector == 3:
        red, green, blue = 0.0, side, chroma
    elif sector == 4:
        red, green, blue = side, 0.0, chroma
    else:
        red, green, blue = chroma, 0.0, side
    return (
        int(round((red + match) * 255)),
        int(round((green + match) * 255)),
        int(round((blue + match) * 255)),
    )


if __name__ == '__main__':
    main()
