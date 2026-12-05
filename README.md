# Logitech G203 Prodigy / G203 LightSync Mouse LED control

Allows you to control the LED lighting of your G203 Prodigy or G203 LightSync Mouse programmatically. \
Inspired by and based on [g810-led](https://github.com/MatMoul/g810-led).
Adapted to python module for CPU load monitor program, using udev and systemd.

## Requirements

- Python 3.5+
- PyUSB 1.0.2+
- **Root privileges**

## Installation

To install and test the project package via the CLI:
```shell
git clone https://github.com/dotmpe/g203-led.git
cd ./g203-led
python -m venv env  # or `virtualenv ./env`
env/bin/pip install -r requirements.txt
```

Change LED to yellow: `sudo ./g203-led solid 00FFFF`.

## CPU Load monitor
The `loadmon` program is a python module that turns the G203 LS into an RGB load
indicator. Call `./env/bin/python -m g203_led.loadmon` to run it directly,
or install the udev and systemd configuration to load and start it on USB insert.

See `INSTALL.sh` that puts everything under `/usr/local`. The manual setup for
just `loadmon` is:
```
sudo cp udev/99-g203-load-led.rules /etc/udev/rules.d/
# Edit systemd Exec to reflect your python venv path to use
sudo cp systemd/g203-load-led@.service /etc/systemd/system/
sudo udevadm control --reload
sudo systemctl daemon-reload
sudo udevadm trigger --action=bind -s usb -a idVendor=046d -a idProduct=c092
```

When active and running, the program updates color each second based on the
1minute load: ranging from dark blue for idle, green/yellow for moderate load,
to orange/red for high to maximum load cq. saturated CPU.

## Usage

```
Logitech G203 Prodigy / Lightsync Mouse LED control

Usage:
    g203-led [lightsync] solid {color} - Solid color mode
    g203-led [lightsync] cycle [{rate} [{brightness}]] - Cycle through all colors
    g203-led [lightsync] breathe {color} [{rate} [{brightness}]] - Single color breathing
    g203-led [lightsync] intro {on|off} - Enable/disable startup effect
    g203-led [lightsync] dpi {dpi} - Set mouse dpi

Arguments:
    Color: RRGGBB (RGB hex value)
    Rate: 1000-60000 (Number of milliseconds. Default: 10000ms)
    Brightness: 1-100 (Percentage. Default: 100%)
    DPI: 200-8000 (Prodigy), 50-8000 (Lightsync)

Assumes Prodigy by default unless "lightsync" is given as the first command argument.
This ensures backward compatibility.
Lightsync additional features:
    g203-led lightsync triple {color color color} - Sets all 3 colors from left to right.
    g203-led lightsync wave {rate} [{brightness} [{direction}]] - Like cycle but appears to move right or left.
    g203-led lightsync blend [{rate} [{brightness}]] - Like breathe with the side colors changing after some delay.
    g203-led lightsync load - Dark blue to red as 1-minute system load rises.

    Direction is either "left" or "right". Default: right).

Note that the lightsync setting will not persist.
There is onboard memory for persistence but it is not used by this script.
```
