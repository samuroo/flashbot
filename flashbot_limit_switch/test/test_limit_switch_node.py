"""Exercise switch polarity and resource cleanup without Pi hardware."""

import importlib.util
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch


class TestLimitSwitch(unittest.TestCase):
    def setUp(self):
        self.gpio = MagicMock()
        self.gpio.gpiochip_open.return_value = 7
        self.gpio.gpio_get_chip_info.return_value = [0, 54, 'gpiochip4', 'pinctrl-rp1']
        self.gpio.gpio_read.return_value = 1
        self.publishers = {}
        owner = self

        class FakeNode:
            def __init__(self, name):
                self.destroy_node = MagicMock()
                self.create_timer = MagicMock()
                self.get_logger = MagicMock()

            def declare_parameter(self, name, default):
                return SimpleNamespace(value=default)

            def create_publisher(self, msg_type, topic, depth):
                owner.publishers[topic] = MagicMock()
                return owner.publishers[topic]

        modules = {
            'lgpio': self.gpio,
            'rclpy': MagicMock(),
            'rclpy.node': SimpleNamespace(Node=FakeNode),
            'rclpy.executors': SimpleNamespace(ExternalShutdownException=type('Shutdown', (Exception,), {})),
            'std_msgs': MagicMock(),
            'std_msgs.msg': SimpleNamespace(Bool=lambda **kw: SimpleNamespace(**kw)),
        }
        with patch.dict(sys.modules, modules):
            path = Path(__file__).parents[1] / 'flashbot_limit_switch' / 'limit_switch_node.py'
            spec = importlib.util.spec_from_file_location('limit_switch_test_module', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        self.node_class = module.LimitSwitchNode

    def test_both_switches_polarity_and_repeated_publication(self):
        node = self.node_class()
        self.gpio.gpio_claim_input.assert_has_calls([
            call(7, 25, self.gpio.SET_PULL_UP), call(7, 6, self.gpio.SET_PULL_UP)])
        node.create_timer.assert_called_once_with(0.02, node.publish_states)
        for levels in ((0, 1), (1, 0), (0, 0), (1, 1), (1, 1)):
            self.gpio.gpio_read.side_effect = levels
            node.publish_states()
            for topic, level in zip(('/LimitL', '/LimitR'), levels):
                self.assertEqual(self.publishers[topic].publish.call_args.args[0].data, level == 0)
        self.assertEqual(self.publishers['/LimitL'].publish.call_count, 6)
        node.close_gpio()
        node.close_gpio()
        self.gpio.gpio_free.assert_has_calls([call(7, 25), call(7, 6)])
        self.gpio.gpiochip_close.assert_called_once_with(7)

    def test_partial_claim_failure_releases_first_pin(self):
        self.gpio.gpio_claim_input.side_effect = [None, RuntimeError('busy')]
        with self.assertRaises(RuntimeError):
            self.node_class()
        self.gpio.gpio_free.assert_called_once_with(7, 25)
        self.gpio.gpiochip_close.assert_called_once_with(7)

    def test_wrong_chip_rejected(self):
        self.gpio.gpio_get_chip_info.return_value = [0, 32, 'gpiochip0', 'other']
        with self.assertRaises(RuntimeError):
            self.node_class()
        self.gpio.gpio_claim_input.assert_not_called()
        self.gpio.gpiochip_close.assert_called_once_with(7)

    def test_read_error_does_not_publish_false_state(self):
        node = self.node_class()
        self.gpio.gpio_read.side_effect = [0, RuntimeError('read failed')]
        with self.assertRaises(RuntimeError):
            node.publish_states()
        for publisher in self.publishers.values():
            self.assertEqual(publisher.publish.call_count, 1)


if __name__ == '__main__':
    unittest.main()
