# SPDX-FileCopyrightText: 2026 Takuma Suzuki
# SPDX-License-Identifier: BSD-3-Clause

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String


class IntervalTimerNode(Node):
    def __init__(self):
        super().__init__('timer_node')

        # 宣言
        self.declare_parameter('work_sec', 1500)
        self.declare_parameter('rest_sec', 300)
        self.declare_parameter('total_sets', 4)
        self.declare_parameter('auto_start', False)

        # パラメータ取得、異常値の補正
        self.work_sec = self._get_positive_int('work_sec', 1500, allow_zero=False)
        self.rest_sec = self._get_positive_int('rest_sec', 300, allow_zero=True)
        self.total_sets = self._get_positive_int('total_sets', 4, allow_zero=True)
        auto_start = bool(self.get_parameter('auto_start').value)

        # 状態変数
        self.phase = 'WORK' if auto_start else 'IDLE'
        self.remaining_sec = self.work_sec if auto_start else 0
        self.current_set = 1

        # パブリッシャー
        self.phase_pub = self.create_publisher(String, '/timer/phase', 10)
        self.rem_pub = self.create_publisher(Int32, '/timer/remaining_sec', 10)
        self.set_pub = self.create_publisher(Int32, '/timer/current_set', 10)

        # 1秒周期のタイマー
        self.timer = self.create_timer(1.0, self._on_timer)
        self.get_logger().info(
            f'IntervalTimerNode started (work={self.work_sec}s, '
            f'rest={self.rest_sec}s, sets={self.total_sets})'
        )

    def _get_positive_int(self, name, default_val, allow_zero=False):
        val = self.get_parameter(name).value
        min_val = 0 if allow_zero else 1
        if not isinstance(val, int) or val < min_val:
            self.get_logger().warn(
                f'Invalid parameter {name}={val}. Using default {default_val}.'
            )
            return default_val
        return val

    def _publish_state(self):
        phase_msg = String()
        phase_msg.data = self.phase
        self.phase_pub.publish(phase_msg)

        rem_msg = Int32()
        rem_msg.data = self.remaining_sec
        self.rem_pub.publish(rem_msg)

        set_msg = Int32()
        set_msg.data = self.current_set
        self.set_pub.publish(set_msg)

    def _advance_phase(self):
        if self.phase == 'WORK':
            if self.total_sets > 0 and self.current_set >= self.total_sets:
                self.phase = 'FINISHED'
                self.remaining_sec = 0
            elif self.rest_sec > 0:
                self.phase = 'REST'
                self.remaining_sec = self.rest_sec
            else:
                self.current_set += 1
                self.phase = 'WORK'
                self.remaining_sec = self.work_sec
        elif self.phase == 'REST':
            self.current_set += 1
            self.phase = 'WORK'
            self.remaining_sec = self.work_sec

    def _on_timer(self):
        self._publish_state()
        if self.phase in ('WORK', 'REST'):
            if self.remaining_sec > 1:
                self.remaining_sec -= 1
            else:
                self._advance_phase()


def main(args=None):
    rclpy.init(args=args)
    node = IntervalTimerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
