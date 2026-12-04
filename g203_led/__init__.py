"""Logitech G203 LightSync LED commands.

Importable wrappers around the LightSync USB control transfers used by
``g203-led.py``. The ``set_ls_*`` helpers each find the mouse, send one
command, and release the interface. ``LightSync`` holds interface 1 open
so a caller can push several solid colors without detaching the kernel
driver in between.

Color, rate, and brightness use the same hex strings as the CLI:

- color: 6 lowercase hex digits, ``RRGGBB``
- rate: 4 hex digits, period in milliseconds
- brightness: 2 hex digits, percentage (the CLI clamps this to 20-100)
- direction: ``"left"`` or ``"right"``
"""

import binascii

import usb.core
import usb.util


class G203Error(Exception):
    """The LightSync command could not be sent."""


VENDOR_ID = 0x046d
LIGHTSYNC_PRODUCT_ID = 0xc092

__all__ = [
    'G203Error',
    'LIGHTSYNC_PRODUCT_ID',
    'LightSync',
    'VENDOR_ID',
    'set_ls_blend',
    'set_ls_breathe',
    'set_ls_cycle',
    'set_ls_intro',
    'set_ls_solid',
    'set_ls_triple',
    'set_ls_wave',
]

_INTERFACE = 0x01
_ONBOARD_MEMORY_OFF = '10ff0e5b010305'
_READ_TIMEOUT_MS = 1000

_dev = None
_wIndex = None


def _solid_command(color):
    return '11ff0e1b0001{}0000000000000001000000'.format(color)


def set_ls_solid(color):
    _send_command(_solid_command(color), disable_ls_onboard_memory=True)


def set_ls_cycle(rate, brightness):
    cmd = '11ff0e1b00020000000000{}{}000001000000'.format(rate, brightness)
    _send_command(cmd, disable_ls_onboard_memory=True)


def set_ls_breathe(color, rate, brightness):
    cmd = '11ff0e1b0004{}{}00{}00000001000000'.format(color, rate, brightness)
    _send_command(cmd, disable_ls_onboard_memory=True)


def set_ls_intro(arg):
    if arg == 'on' or arg == '1':
        toggle = '01'
    elif arg == 'off' or arg == '0':
        toggle = '02'
    else:
        raise G203Error('Invalid value.')
    cmd = '11ff0e3b010001{}000000000000000000000000'.format(toggle)
    _send_command(cmd, disable_ls_onboard_memory=False)


def set_ls_triple(color_left, color_middle, color_right):
    cmd = '11ff121b01{}02{}03{}00000000'.format(color_left, color_middle, color_right)
    _send_command(cmd, disable_ls_onboard_memory=False)


def set_ls_wave(rate, brightness, direction):
    rate_U8 = rate[0:2]
    rate_L8 = rate[2:4]
    state = '01'
    if direction == 'left':
        state = '06'
    cmd = '11ff0e1b0003000000000000{}{}{}{}01000000'.format(rate_L8, state, brightness, rate_U8)
    _send_command(cmd, disable_ls_onboard_memory=True)


def set_ls_blend(rate, brightness):
    rate_U8 = rate[0:2]
    rate_L8 = rate[2:4]
    cmd = '11ff0e1b0006000000000000{}{}{}0001000000'.format(rate_L8, rate_U8, brightness)
    _send_command(cmd, disable_ls_onboard_memory=True)


def _clear_ls_buffer():
    try:
        while True:
            _dev.read(0x82, 20)
    except usb.core.USBError:
        return


def _send_command(data, disable_ls_onboard_memory=False, clear_ls_buf=False):
    _attach_mouse()

    if clear_ls_buf:
        _clear_ls_buffer()

    if disable_ls_onboard_memory:
        _dev.ctrl_transfer(0x21, 0x09, 0x210, _wIndex, binascii.unhexlify(_ONBOARD_MEMORY_OFF))
        _dev.read(0x82, 20)

    wValue = 0x211
    if len(data) == 14:
        wValue = 0x210

    _dev.ctrl_transfer(0x21, 0x09, wValue, _wIndex, binascii.unhexlify(data))
    _dev.read(0x82, 20)

    if data[0:8] == '11ff121b':
        apply_triple_cmd = '11ff127b00000000000000000000000000000000'
        _dev.ctrl_transfer(0x21, 0x09, 0x211, _wIndex, binascii.unhexlify(apply_triple_cmd))
        _dev.read(0x82, 20)

    if clear_ls_buf:
        _clear_ls_buffer()

    _detach_mouse()


def _attach_mouse():
    global _dev
    global _wIndex
    _dev = usb.core.find(idVendor=VENDOR_ID, idProduct=LIGHTSYNC_PRODUCT_ID)
    if _dev is None:
        raise G203Error(
            'Device {:04x}:{:04x} not found.'.format(VENDOR_ID, LIGHTSYNC_PRODUCT_ID)
        )
    _wIndex = _INTERFACE
    if _dev.is_kernel_driver_active(_wIndex) is True:
        _dev.detach_kernel_driver(_wIndex)
        usb.util.claim_interface(_dev, _wIndex)


class LightSync:
    """Keep the LightSync vendor interface claimed across color updates.

    Entering the session finds ``046d:c092``, detaches the kernel driver
    on interface 1 when it is attached, claims that interface, and
    disables onboard memory once. ``set_solid`` then sends only the
    solid-color transfer. Exiting releases the interface and reattaches
    the kernel driver when this session detached it.
    """

    def __init__(self):
        self._dev = None
        self._reattach = False

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self.close()
        except usb.core.USBError:
            if exc_type is None:
                raise
        return False

    def open(self):
        if self._dev is not None:
            raise G203Error('LightSync session is already open.')
        dev = usb.core.find(idVendor=VENDOR_ID, idProduct=LIGHTSYNC_PRODUCT_ID)
        if dev is None:
            raise G203Error(
                'Device {:04x}:{:04x} not found.'.format(VENDOR_ID, LIGHTSYNC_PRODUCT_ID)
            )
        self._dev = dev
        self._reattach = False
        try:
            if dev.is_kernel_driver_active(_INTERFACE) is True:
                dev.detach_kernel_driver(_INTERFACE)
                self._reattach = True
            usb.util.claim_interface(dev, _INTERFACE)
            self._write(binascii.unhexlify(_ONBOARD_MEMORY_OFF), 0x210)
        except Exception:
            try:
                self.close()
            except usb.core.USBError:
                pass
            raise

    def close(self):
        dev = self._dev
        if dev is None:
            return
        self._dev = None
        reattach = self._reattach
        self._reattach = False
        release_error = None
        try:
            usb.util.release_interface(dev, _INTERFACE)
        except usb.core.USBError as exc:
            release_error = exc
        if reattach:
            dev.attach_kernel_driver(_INTERFACE)
        if release_error is not None:
            raise release_error

    def set_solid(self, color):
        if self._dev is None:
            raise G203Error('LightSync session is not open.')
        self._write(binascii.unhexlify(_solid_command(color)), 0x211)

    def _write(self, payload, wValue):
        self._dev.ctrl_transfer(0x21, 0x09, wValue, _INTERFACE, payload)
        self._dev.read(0x82, 20, _READ_TIMEOUT_MS)


def _detach_mouse():
    global _dev
    global _wIndex
    if _wIndex is not None:
        usb.util.release_interface(_dev, _wIndex)
        _dev.attach_kernel_driver(_wIndex)
        _dev = None
        _wIndex = None
