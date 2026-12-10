#!/bin/bash
# SPDX-FileCopyrightText: 2026 Takuma Suzuki
# SPDX-License-Identifier: BSD-3-Clause

set -e

dir=~
[ "$1" != "" ] && dir="$1"

source /opt/ros/jazzy/setup.bash
source "$dir/ros2_ws/install/setup.bash"

# テスト終了時にバックグラウンドのノードを停止
cleanup() {
    if [ -n "$NODE_PID" ]; then
        pkill -P "$NODE_PID" 2>/dev/null || true
        kill "$NODE_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

# work_sec に余裕を持たせて起動
ros2 run interval_timer timer_node --ros-args \
    -p work_sec:=30 -p rest_sec:=10 -p total_sets:=1 -p auto_start:=false &
NODE_PID=$!

sleep 2

# 1. 初期状態が IDLE であることを確認
phase=$(timeout 5 ros2 topic echo /timer/phase --once | grep "data:" | awk '{print $2}')
[ "$phase" = "IDLE" ] || { echo "Expected IDLE, got $phase"; exit 1; }

# 2. /timer/start で WORK に遷移することを確認
res=$(ros2 service call /timer/start std_srvs/srv/Trigger)
echo "$res" | grep -q "success=True" || { echo "Start failed: $res"; exit 1; }
phase=$(timeout 5 ros2 topic echo /timer/phase --once | grep "data:" | awk '{print $2}')
[ "$phase" = "WORK" ] || { echo "Expected WORK, got $phase"; exit 1; }

# 3. /timer/pause で PAUSED に遷移することを確認
res=$(ros2 service call /timer/pause std_srvs/srv/Trigger)
echo "$res" | grep -q "success=True" || { echo "Pause failed: $res"; exit 1; }
phase=$(timeout 5 ros2 topic echo /timer/phase --once | grep "data:" | awk '{print $2}')
[ "$phase" = "PAUSED" ] || { echo "Expected PAUSED, got $phase"; exit 1; }

# 4. 再開後、/timer/skip で FINISHED に遷移することを確認
ros2 service call /timer/start std_srvs/srv/Trigger > /dev/null
res=$(ros2 service call /timer/skip std_srvs/srv/Trigger)
echo "$res" | grep -q "success=True" || { echo "Skip failed: $res"; exit 1; }
phase=$(timeout 5 ros2 topic echo /timer/phase --once | grep "data:" | awk '{print $2}')
[ "$phase" = "FINISHED" ] || { echo "Expected FINISHED, got $phase"; exit 1; }

# 5. /timer/reset で IDLE に戻ることを確認
res=$(ros2 service call /timer/reset std_srvs/srv/Trigger)
echo "$res" | grep -q "success=True" || { echo "Reset failed: $res"; exit 1; }
phase=$(timeout 5 ros2 topic echo /timer/phase --once | grep "data:" | awk '{print $2}')
[ "$phase" = "IDLE" ] || { echo "Expected IDLE after reset, got $phase"; exit 1; }

echo "All tests passed"
