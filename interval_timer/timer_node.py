# SPDX-FileCopyrightText: 2026 Takuma Suzuki
# SPDX-License-Identifier: BSD-3-Clause

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import Int32, String
from std_srvs.srv import Trigger


class IntervalTimerNode(Node):
    def __init__(self):
        super().__init__('timer_node')

        # 宣言
        self.declare_parameter('work_sec', 1500)
        self.declare_parameter('rest_sec', 300)
        self.declare_parameter('total_sets', 4)
        self.declare_parameter('auto_start', False)

        # パラメータ取得
        self.work_sec = self._get_positive_int('work_sec', 1500, allow_zero=False)
        self.rest_sec = self._get_positive_int('rest_sec', 300, allow_zero=True)
        self.total_sets = self._get_positive_int('total_sets', 4, allow_zero=True)
        auto_start = bool(self.get_parameter('auto_start').value)

        # 状態変数
        self.phase = 'WORK' if auto_start else 'IDLE'
        self.paused_phase = None
        self.remaining_sec = self.work_sec if auto_start else 0
        self.current_set = 1

        # パブリッシャ
        self.phase_pub = self.create_publisher(String, '/timer/phase', 10)
        self.rem_pub = self.create_publisher(Int32, '/timer/remaining_sec', 10)
        self.set_pub = self.create_publisher(Int32, '/timer/current_set', 10)

        # サービス
        self.create_service(Trigger, '/timer/start', self._handle_start)
        self.create_service(Trigger, '/timer/pause', self._handle_pause)
        self.create_service(Trigger, '/timer/skip', self._handle_skip)
        self.create_service(Trigger, '/timer/reset', self._handle_reset)

        # 1秒周期タイマー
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

    def _handle_start(self, request, response):
        if self.phase in ('IDLE', 'FINISHED'):
            self.current_set = 1
            self.phase = 'WORK'
            self.paused_phase = None
            self.remaining_sec = self.work_sec
            response.success = True
            response.message = 'Timer started.'
        elif self.phase == 'PAUSED' and self.paused_phase is not None:
            self.phase = self.paused_phase
            self.paused_phase = None
            response.success = True
            response.message = f'Timer resumed ({self.phase}).'
        else:
            response.success = False
            response.message = 'Timer is already running.'
        return response

    def _handle_pause(self, request, response):
        if self.phase in ('WORK', 'REST'):
            self.paused_phase = self.phase
            self.phase = 'PAUSED'
            response.success = True
            response.message = 'Timer paused.'
        else:
            response.success = False
            response.message = f'Cannot pause in phase: {self.phase}.'
        return response

    def _handle_skip(self, request, response):
        if self.phase in ('WORK', 'REST'):
            self._advance_phase()
            response.success = True
            response.message = f'Skipped to {self.phase}.'
        else:
            response.success = False
            response.message = f'Cannot skip in phase: {self.phase}.'
        return response

    def _handle_reset(self, request, response):
        self.phase = 'IDLE'
        self.paused_phase = None
        self.remaining_sec = 0
        self.current_set = 1
        response.success = True
        response.message = 'Timer reset.'
        return response


def main(args=None):
    rclpy.init(args=args)
    node = IntervalTimerNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
