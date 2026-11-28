import time
from scservo_sdk import PortHandler, COMM_SUCCESS
from scservo_sdk.sms_sts import sms_sts

PORT = "/dev/ttyACM0"
BAUDRATE = 1000000
SERVO_IDS = (2, 3)
START_POSITIONS = (0, 2048)  # 0 and 180 degrees
INIT_SPEED = 150
WALK_SPEED = 300
ACC = 20

port = PortHandler(PORT)
st = sms_sts(port)


def check(reply):
    *values, result, error = reply
    if result != COMM_SUCCESS or error != 0:
        raise RuntimeError(f"Servo error: {result}, {error}")
    return values


def set_mode(servo_id, mode):
    check(st.unLockEprom(servo_id))
    try:
        check(st.write1ByteTxRx(servo_id, 33, mode))
    finally:
        check(st.LockEprom(servo_id))


if not port.openPort():
    raise RuntimeError("Could not open serial port")

try:
    if not port.setBaudRate(BAUDRATE):
        raise RuntimeError("Could not set baud rate")

    for servo_id in SERVO_IDS:
        check(st.ping(servo_id))

    # Position mode: move slowly to the starting angles.
    for servo_id in SERVO_IDS:
        check(st.write1ByteTxRx(servo_id, 40, 0))  # Torque off
    for servo_id, position in zip(SERVO_IDS, START_POSITIONS):
        set_mode(servo_id, 0)
        check(st.WritePosEx(servo_id, position, INIT_SPEED, ACC))
    for servo_id in SERVO_IDS:
        check(st.write1ByteTxRx(servo_id, 40, 1))  # Torque on

    print("Starting: ID 2 -> 0 degrees, ID 3 -> 180 degrees")
    deadline = time.monotonic() + 30
    time.sleep(0.2)
    while True:
        ready = True
        for servo_id, target in zip(SERVO_IDS, START_POSITIONS):
            position, = check(st.ReadPos(servo_id))
            moving, = check(st.ReadMoving(servo_id))
            distance = abs((position - target + 2048) % 4096 - 2048)
            ready = ready and distance <= 20 and moving == 0
        if ready:
            break
        if time.monotonic() > deadline:
            raise RuntimeError("Starting positions not reached")
        time.sleep(0.05)

    time.sleep(1)

    # Wheel mode: continuous positive / negative rotation, no reversing.
    for servo_id in SERVO_IDS:
        check(st.write1ByteTxRx(servo_id, 40, 0))
        check(st.WriteSpec(servo_id, 0, ACC))
        set_mode(servo_id, 1)
    for servo_id in SERVO_IDS:
        check(st.write1ByteTxRx(servo_id, 40, 1))
    check(st.WriteSpec(2, WALK_SPEED, ACC))
    check(st.WriteSpec(3, -WALK_SPEED, ACC))
    print("Walking: ID 2 positive, ID 3 negative. Ctrl+C to stop.")

    while True:
        for servo_id in SERVO_IDS:
            check(st.ReadPosSpeed(servo_id))
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nStopped")

finally:
    for servo_id in SERVO_IDS:
        try:
            check(st.write1ByteTxRx(servo_id, 40, 0))  # Release torque
            check(st.WriteSpec(servo_id, 0, ACC))
        except Exception as exc:
            print(f"Could not stop ID {servo_id}: {exc}")
    port.closePort()