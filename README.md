# Flashbot V2 README

## Build and source

Run on the Pi, outside the Python virtual environment. Build all workspace packages:

```bash
source /opt/ros/jazzy/setup.bash && cd ~/flashbot_ws && colcon build --symlink-install
```

Source in each new terminal (and again after building):

```bash
source /opt/ros/jazzy/setup.bash && source ~/flashbot_ws/install/setup.bash && source ~/camera_ws/install/local_setup.bash
```

## Pi overview

- Hostname: `flashbot-1`
- Username: `flashbot-1`
- Password: `flashbot`
- OS: Ubuntu 24.04.5 LTS
- Serial device access enabled with `sudo usermod -aG dialout "$USER"`
- Camera device access enabled with `sudo usermod -aG video "$USER"`
- Added a alias in /.bash_aliases.
	- source_ros2: Source ros2 jazzy

### Installed on venv
Python packages installed in the repository's `venv` on the Pi:
- `ftservo-python-sdk` — servo control.

## Interface

`flashbot_web` serves a small Flask page at **http://flashbot-1.local:5000**.
Hover over the video area and click **Preview**; click **Stop Preview** to disconnect
the video. A green dot marks the latest detected person's center and disappears
when nobody is detected or results stop. Camera FPS and Person Detection FPS sit
below the video; the right side is reserved for later updates.

Install in the existing Pi venv:

```bash
source ~/flashbot_ws/src/flashbot/venv/bin/activate
python -m pip install 'Flask>=3,<4' 'waitress>=3,<4'
deactivate
```

Build and source using the commands at the top. With the camera and person
detector running in their own terminals, start the interface:

```bash
ros2 launch flashbot_bringup interface.launch.py
```

This reuses the existing camera stream on port 8080. Stopping Preview leaves the
camera and detector running. FPS measures received camera messages; Person
Detection FPS measures completed detections, including frames without a person.
Optional launch arguments: `port:=5000` and `video_port:=8080`.

## LED

`flashbot_led_driver` runs `led_node`, controlling the MOSFET gate on **BCM GPIO 13
(physical pin 33)**. The LED is powered from the Pi's 5 V supply pin;
GPIO 13 only controls the MOSFET gate. The MOSFET source connects to Pi ground.
Keep the 330 ohm gate resistor and
100 kohm pull-down. Starts OFF and switches LOW on normal shutdown.

Installed GPIO support on the Pi with `sudo apt install python3-lgpio`.

Build and run on the Pi, outside the Python virtual environment:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/flashbot_ws
colcon build --symlink-install --packages-select flashbot_led_driver
source install/setup.bash
ros2 run flashbot_led_driver led_node
```

In another terminal, source ROS and the workspace, then control the LED:

```bash
source /opt/ros/jazzy/setup.bash
source ~/flashbot_ws/install/setup.bash
ros2 service call /led/set std_srvs/srv/SetBool "{data: true}"   # ON
ros2 service call /led/set std_srvs/srv/SetBool "{data: false}"  # OFF
ros2 topic pub --once /led/brightness std_msgs/msg/UInt8 "{data: 128}"
```

`/led/set`: `true` = fully ON, `false` = OFF. `/led/brightness`: `0` = OFF,
`255` = fully ON, `128` = about half brightness. The latest command takes effect.
Uses 500 Hz software PWM; if PWM
fails, the node logs an error and keeps ON/OFF control available. Stop with
`Ctrl+C`. The external pull-down holds the gate LOW after GPIO is released.

Defaults to `/dev/gpiochip4` (RP1 on this Pi), which your user already has
access to through `dialout`. If the RP1 controller number changes, use
`ros2 run flashbot_led_driver led_node --ros-args -p gpiochip:=0` with its actual number.

## Limit switches

`flashbot_limit_switch` publishes `std_msgs/msg/Bool` on `/LimitL` (left,
**BCM GPIO 25, physical pin 22**) and `/LimitR` (right,
**BCM GPIO 6, physical pin 31**). Wire each switch's **COM to Pi GND** and
**NO to its GPIO**. Internal pull-ups keep released inputs high; pressing
closes the contact to ground and publishes `true` (ON), releasing publishes
`false` (OFF). Uses the existing `python3-lgpio` dependency.

Both states publish every 20 ms (50 Hz); changes also print in the terminal.
This first version has no debounce, so contact bounce may appear and pulses
shorter than a polling interval may be missed. It only reports switch states.

Build and test on the Pi outside the venv:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/flashbot_ws
colcon build --symlink-install --packages-select flashbot_limit_switch flashbot_led_driver flashbot_servo_driver
source install/setup.bash
ros2 launch flashbot_limit_switch limit_switch.launch.py
```

Press and release each switch and check its ON/OFF log. To inspect messages,
run `ros2 topic echo /LimitL` and `ros2 topic echo /LimitR` in separate sourced
terminals. Stop with Ctrl+C. Defaults to RP1 `/dev/gpiochip4`, like the LED
node; override with `gpiochip:=0` if RP1 has that number on your Pi.

The driver packages are now `flashbot_led_driver` and `flashbot_servo_driver`;
use these names when building/running. Old install artifacts can still expose
the previous names until the workspace is cleaned and rebuilt.

## Person Detection

`flashbot_vision/person_detector` runs YOLO26n with NCNN on the CPU, independent
of movement. It processes the latest camera frame at 640x640 and confidence 0.25.
It detects people without requiring a visible head; partial-body detections are
possible but not guaranteed. No extra camera process is created.

- Subscribes: `/camera_node/image_raw` (`sensor_msgs/msg/Image`).
- Publishes: `/person_detected` (`std_msgs/msg/Bool`) for every processed frame.
- Publishes: `/person_position` (`std_msgs/msg/Int32MultiArray`), `[x, y]` center
  of the highest-confidence person in original image pixels (origin: top-left).
  No position is published when nobody is detected; use the Bool to invalidate
  the previous position. No new results are published if camera frames stop.

Dependencies on the Pi, using the existing system-site-packages venv. CPU-only
PyTorch avoids CUDA downloads; NumPy/OpenCV constraints preserve ROS compatibility:

```bash
source /opt/ros/jazzy/setup.bash
source ~/flashbot_ws/src/flashbot/venv/bin/activate
python -m pip install 'torch==2.15.0+cpu' 'torchvision==0.29.2+cpu' --index-url https://download.pytorch.org/whl/cpu
python -m pip install 'numpy<2' 'opencv-python==4.11.0.86' 'ultralytics==8.4.213' 'ncnn==1.0.20261020' 'pnnx==20260526'
```

Download/export once ([official NCNN instructions](https://docs.ultralytics.com/integrations/ncnn/)):

```bash
mkdir -p ~/flashbot_ws/models
cd ~/flashbot_ws/models
python -c 'from ultralytics import YOLO; YOLO("yolo26n.pt").export(format="ncnn", imgsz=640, device="cpu")'
deactivate
cd ~/flashbot_ws
colcon build --symlink-install --packages-select flashbot_vision flashbot_bringup
source install/setup.bash
```

With the existing camera running (see Camera below), start the detector separately:

```bash
source /opt/ros/jazzy/setup.bash
source ~/flashbot_ws/install/setup.bash
ros2 launch flashbot_bringup person_detection.launch.py
```

The launch file stays in `flashbot_bringup` and starts the node from `flashbot_vision`.
It uses the existing venv's Python explicitly. Optional arguments:
`confidence:=0.3`, `image_topic:=/camera_node/image_raw`, `model:=/path/to/ncnn_model`,
`python:=/path/to/venv/bin/python`. Stop with `Ctrl+C`.

Monitor in another sourced terminal (run each echo separately):

```bash
ros2 topic echo /person_detected
ros2 topic echo /person_position
```

Every five seconds the node logs status, processed FPS, inference time, and latency
from frame receipt to result (not sensor exposure time). Old pending frames are dropped.

Tested on this Pi on 15 November 2026: live 640x480 camera, 640x640 inference,
about **5 FPS** after warm-up, **194-200 ms inference**, **229-267 ms receipt-to-result**
in steady intervals (brief dips to 2.6-3.7 FPS). Blank images, multiple people,
and a headless crop passed ROS output checks; partial-body accuracy varies by scene.
The system build still prints the existing `pytest-repeat` metadata warning.

## Camera

Camera sensor is the IMX708, on CAM0. The packaged camera driver failed
with `Unable to acquire a CFE instance`, so we used Raspberry Pi's libcamera
and built it together with `camera_ros` in `~/camera_ws`.

Source: [official camera_ros build instructions](https://github.com/christianrauch/camera_ros#build-instructions),
using the Raspberry Pi fork, and [libcamera build dependencies](https://libcamera.org/getting-started.html#dependencies).

### Setup on the Pi

Originally installed:

```bash
sudo apt install ros-jazzy-camera-ros ros-jazzy-web-video-server
```

Additional build dependencies installed (the other core dependencies were already present):

```bash
sudo apt update
sudo apt install -y meson ninja-build python3-colcon-meson \
  python3-ply libyaml-dev \
  ros-jazzy-ament-cmake-clang-format \
  ros-jazzy-ament-cmake-mypy \
  ros-jazzy-ament-cmake-pyflakes
```

Source download and build commands, run outside the Python virtual environment:

```bash
mkdir -p ~/camera_ws/src
cd ~/camera_ws/src
git clone https://github.com/raspberrypi/libcamera.git
git clone https://github.com/christianrauch/camera_ros.git

source /opt/ros/jazzy/setup.bash
cd ~/camera_ws
rosdep check --from-paths src --ignore-src --rosdistro jazzy --skip-keys=libcamera
colcon build --executor sequential --event-handlers console_direct+
```

Source versions used on 10 November 2026: libcamera `v0.8.0+rpt20261104`
(`9fe1678b8ad5fbae875942b55b58ade23014194c`) and camera_ros `0.8.1`
(`9e94b5b6d6cacbe77dc893d54735f06b4a2fd16f`). The original apt packages remain installed.

### Run

Source the camera workspace last in each new terminal so ROS uses the built driver.
Defaults: camera 0, 640×480, port 8080.

```bash
source /opt/ros/jazzy/setup.bash
source ~/flashbot_ws/install/setup.bash
source ~/camera_ws/install/local_setup.bash
ros2 launch flashbot_bringup camera.launch.py
```
To change the parameters.
```bash
ros2 launch flashbot_bringup camera.launch.py camera:=0 width:=1280 height:=720 port:=8081
```

View the camera at `http://flashbot-1.local:8080/stream?topic=/camera_node/image_raw`.
Use the Pi's IP address if the hostname does not work. If you change `port`,
use that port in the URL. Stop with `Ctrl+C`.

Verified on 10 November 2026: both nodes ran, `/camera_node/image_raw` published
at about 30 FPS, and the HTTP snapshot and MJPEG stream worked from the laptop
at 640×480. Both nodes stopped cleanly. The camera is not calibrated yet;
the missing calibration file message does not prevent streaming.

Checks used in another terminal with the same workspaces sourced:

```bash
ros2 pkg prefix camera_ros  # should point into ~/camera_ws/install
ros2 node list
timeout 8s ros2 topic hz /camera_node/image_raw
curl --max-time 10 -o /tmp/flashbot-camera-test.jpg 'http://127.0.0.1:8080/snapshot?topic=/camera_node/image_raw'
file /tmp/flashbot-camera-test.jpg
```
