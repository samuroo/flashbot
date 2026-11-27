import time
from scservo_sdk import PortHandler, scscl, COMM_SUCCESS
from scservo_sdk.sms_sts import sms_sts

PORT = "/dev/ttyACM0"
BAUDRATE = 1000000

SC_ID = 0
ST_ID = 1

SPEED = 300
ACC = 20

port = PortHandler(PORT)

sc = scscl(port)
st = sms_sts(port)

if not port.openPort():
    raise RuntimeError("Could not open serial port")

try:
    if not port.setBaudRate(BAUDRATE):
        raise RuntimeError("Could not set baud rate")

    while True:
        for sc_pos, st_pos in [(358, 1536), (665, 2560)]:

            print(f"SC15: {sc_pos}, ST3020: {st_pos}")

            result, error = sc.WritePos(
                SC_ID, sc_pos, 0, SPEED
            )

            if result != COMM_SUCCESS or error != 0:
                print(f"SC15 error: {result}, {error}")

            result, error = st.WritePosEx(
                ST_ID, st_pos, SPEED, ACC
            )

            if result != COMM_SUCCESS or error != 0:
                print(f"ST3020 error: {result}, {error}")

            time.sleep(5)

except KeyboardInterrupt:
    print("\nStopped")

finally:
    port.closePort()

