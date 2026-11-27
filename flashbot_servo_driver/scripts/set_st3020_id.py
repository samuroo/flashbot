import time
from scservo_sdk import PortHandler, COMM_SUCCESS
from scservo_sdk.sms_sts import sms_sts, SMS_STS_ID

PORT = "/dev/ttyACM0"
BAUDRATE = 1000000

OLD_ID = 1
NEW_ID = 3

port = PortHandler(PORT)
servo = sms_sts(port)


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
    servo.write1ByteTxRx(OLD_ID, SMS_STS_ID, NEW_ID)
    time.sleep(0.2)

    # Lock EEPROM using new ID
    check(servo.LockEprom(NEW_ID))

    # Verify new ID
    model, result, error = servo.ping(NEW_ID)
    check((result, error))

    print(f"Successfully changed ID {OLD_ID} to {NEW_ID}")

finally:
    port.closePort()

