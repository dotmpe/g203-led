# Logitech G203 Prodigy / G203 LightSync Mouse LED control

Allows you to control the LED lighting of your G203 Prodigy or G203 LightSync Mouse programmatically. \
Inspired by and based on [g810-led](https://github.com/MatMoul/g810-led).

## Requirements

- Python 3.5+
- PyUSB 1.0.2+
- **Root privileges**

## Installation

Setup project package and CLI:
```shell
git clone https://github.com/smasty/g203-led.git
python -m venv env  # or `virtualenv ./env`
env/bin/pip install -r requirements.txt
```

To test LED control, run (as root): `sudo ./g203-led.py solid 00FFFF`

To install loadmon RGB load indicator for G203 lightsync:
```
sudo cp udev/99-g203-load-led.rules /etc/udev/rules.d/
sudo cp systemd/g203-load-led@.service /etc/systemd/system/
sudo udevadm control --reload
sudo systemctl daemon-reload
sudo udevadm trigger --action=add -s usb -a idVendor=046d -a idProduct=c092
```

When active the program updates color each second, based on 1minute load.
Dark blue for idle, green/yellow for moderate load, and orange/red for high to maximum load cq. saturated CPU.


## Usage

```
Usage:
    g203-led [lightsync] solid {color} - Solid color mode
    g203-led [lightsync] cycle [{rate} [{brightness}]] - Cycle through all colors
    g203-led [lightsync] breathe {color} [{rate} [{brightness}]] - Single color breathing
    g203-led [lightsync] intro {on|off} - Enable/disable startup effect
    g203-led [lightsync] dpi {dpi} - Set mouse dpi

Arguments:
    Color: RRGGBB (RGB hex value)
    Rate: 100-60000 (Number of milliseconds. Default: 10000ms)
    Brightness: 0-100 (Percentage. Default: 100%)
    DPI: 200-8000 (Prodigy), 50-8000 (Lightsync)

Additional features for G203 LightSync:
    g203-led lightsync triple {color color color} - Sets all 3 colors from left to right.
    g203-led lightsync wave {rate} [{brightness} [{direction}]] - Like cycle but appears to move right or left.
    g203-led lightsync blend [{rate} [{brightness}]] - Like breathe with the side colors changing after some delay.
	g203-led lightsync load - Dark blue to red as 1-minute system load rises.
    
    Direction is either "left" or "right". Default: right).

Note that the lightsync setting will not persist.
There is onboard memory for persistence but it is not used by this script.
```
