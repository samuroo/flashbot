import time
from scservo_sdk import PortHandler, scscl, COMM_SUCCESS

PORT = "/dev/ttyACM0"
BAUDRATE = 1000000

OLD_ID = 1
NEW_ID = 0

ID_ADDRESS = 5

port = PortHandler(PORT)
servo = scscl(port)


def check(response):
    result, error = response
    if result != COMM_SUCCESS or error != 0:
        raise RuntimeError(f"Servo error: {result}, {error}")


if not port.openPort():
    raise RuntimeError("Could not open port")

try:
    if not port.setBaudRate(BAUDRATE):
        raise RuntimeError("Could not set baud rate")

    # Check original ID
    model, result, error = servo.ping(OLD_ID)
    check((result, error))

    # Unlock EEPROM
    check(servo.unLockEprom(OLD_ID))

    # Change ID
    servo.write1ByteTxRx(OLD_ID, ID_ADDRESS, NEW_ID)
    time.sleep(0.2)

    # Lock EEPROM
    check(servo.LockEprom(NEW_ID))

    # Verify new ID
    model, result, error = servo.ping(NEW_ID)
    check((result, error))

    print(f"Successfully changed ID {OLD_ID} to {NEW_ID}")

finally:
    port.closePort()

