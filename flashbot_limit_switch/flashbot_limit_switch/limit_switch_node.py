"""Publish normally-open switches: COM to ground, NO to BCM GPIO."""

import lgpio
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Bool


class LimitSwitchNode(Node):
    SWITCHES = (('LimitL', 25), ('LimitR', 6))

    def __init__(self):
        super().__init__('limit_switch_node')
        self.gpio_handle = None
        self.claimed = []
        self.outputs = {}
        self.previous = {}
        chip = self.declare_parameter('gpiochip', 4).value
        try:
            self.gpio_handle = lgpio.gpiochip_open(chip)
            if lgpio.gpio_get_chip_info(self.gpio_handle)[3] != 'pinctrl-rp1':
                raise RuntimeError(f'gpiochip{chip} is not the Pi 5 RP1 controller')
            for name, pin in self.SWITCHES:
                lgpio.gpio_claim_input(self.gpio_handle, pin, lgpio.SET_PULL_UP)
                self.claimed.append(pin)
                self.outputs[name] = self.create_publisher(Bool, '/' + name, 1)
            self.publish_states()
            self.create_timer(0.02, self.publish_states)
        except Exception:
            self.close_gpio()
            self.destroy_node()
            raise

    def publish_states(self):
        # Read both before publishing; a read failure must not become "released".
        states = [(name, lgpio.gpio_read(self.gpio_handle, pin) == 0)
                  for name, pin in self.SWITCHES]
        for name, pressed in states:
            self.outputs[name].publish(Bool(data=pressed))
            if self.previous.get(name) != pressed:
                self.get_logger().info(f'{name}: {"ON" if pressed else "OFF"}')
                self.previous[name] = pressed

    def close_gpio(self):
        if self.gpio_handle is None:
            return
        for pin in self.claimed:
            try:
                lgpio.gpio_free(self.gpio_handle, pin)
            except Exception as exc:
                self.get_logger().error(f'GPIO cleanup: {exc}')
        self.claimed.clear()
        try:
            lgpio.gpiochip_close(self.gpio_handle)
        finally:
            self.gpio_handle = None


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = LimitSwitchNode()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        try:
            if node is not None:
                try:
                    node.close_gpio()
                finally:
                    node.destroy_node()
        finally:
            if rclpy.ok():
                rclpy.shutdown()
