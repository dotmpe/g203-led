#! /bin/sh
#
# Distributed under terms of the MIT license.

prefix=/usr/local
venv=$prefix/lib/g203-led
sudo python3 -m venv "$venv"
sudo "$venv/bin/pip" install -r requirements.txt
site=$("$venv/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
sudo install -D -m 644 -t "$site/g203_led" g203_led/__init__.py g203_led/loadmon.py
sudo install -D -m 755 g203-led.py "$venv/g203-led.py"
sudo install -D -m 755 /dev/stdin "$prefix/bin/g203-led" <<EOF
#!/bin/sh
exec $venv/bin/python $venv/g203-led.py "\$@"
EOF
sudo install -D -m 644 systemd/g203-load-led@.service $prefix/lib/systemd/system/g203-load-led@.service
sudo install -D -m 644 udev/99-g203-load-led.rules $prefix/lib/udev/rules.d/99-g203-load-led.rules
sudo systemctl daemon-reload
sudo udevadm control --reload
sudo udevadm trigger --action=bind -s usb -a idVendor=046d -a idProduct=c092
