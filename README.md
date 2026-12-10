# interval_timer

[![test](https://github.com/takuma926/interval_timer/actions/workflows/test.yml/badge.svg)](https://github.com/takuma926/interval_timer/actions/workflows/test.yml)

作業時間（`WORK`）と休憩時間（`REST`）を自動で切り替える ROS 2 用のインターバルタイマーです。現在の状態をトピックで配信し、サービス経由で開始・一時停止・スキップ・リセットを行えます。

## 動作環境

- OS: Ubuntu 24.04 LTS
- ROS 2: Jazzy Jalisco
- Python: 3.12

## インストールとビルド

```
$ cd ~/ros2_ws/src
$ git clone https://github.com/takuma926/interval_timer.git
$ cd ~/ros2_ws
$ colcon build --packages-select interval_timer
$ source install/setup.bash
```

## 使い方

### ノードの起動

デフォルト設定（作業 25 分、休憩 5 分、4 セット、手動開始）で起動します。

```
$ ros2 run interval_timer timer_node
[INFO] [1700000000.000000000] [timer_node]: IntervalTimerNode started (work=1500s, rest=300s, sets=4)
```

パラメータを指定して起動する例（作業 10 秒、休憩 5 秒、2 セット、自動開始）：

```
$ ros2 run interval_timer timer_node --ros-args -p work_sec:=10 -p rest_sec:=5 -p total_sets:=2 -p auto_start:=true
[INFO] [1700000000.000000000] [timer_node]: IntervalTimerNode started (work=10s, rest=5s, sets=2)
```

### 状態の確認（トピック）

別ターミナルで現在のフェーズ、残り秒数、セット数を確認できます。

```
$ ros2 topic echo /timer/phase
data: WORK
---
```

```
$ ros2 topic echo /timer/remaining_sec
data: 10
---
```

```
$ ros2 topic echo /timer/current_set
data: 1
---
```

### タイマーの操作（サービス）

開始（または一時停止からの再開）：

```
$ ros2 service call /timer/start std_srvs/srv/Trigger
response:
std_srvs.srv.Trigger_Response(success=True, message='Timer started.')
```

一時停止：

```
$ ros2 service call /timer/pause std_srvs/srv/Trigger
response:
std_srvs.srv.Trigger_Response(success=True, message='Timer paused.')
```

現在のフェーズをスキップ：

```
$ ros2 service call /timer/skip std_srvs/srv/Trigger
response:
std_srvs.srv.Trigger_Response(success=True, message='Skipped to REST.')
```

初期状態（IDLE）へリセット：

```
$ ros2 service call /timer/reset std_srvs/srv/Trigger
response:
std_srvs.srv.Trigger_Response(success=True, message='Timer reset.')
```

## ノードとインターフェース仕様

### ノード: timer_node

指定された作業時間・休憩時間・セット数に従ってカウントダウンを行い、状態を 1 Hz で配信するノードです。

### パブリッシュするトピック

|トピック名|メッセージ型|内容|
|---|---|---|
|/timer/phase|std_msgs/msg/String|現在の状態（IDLE, WORK, REST, PAUSED, FINISHED）|
|/timer/remaining_sec|std_msgs/msg/Int32|現在のフェーズの残り秒数|
|/timer/current_set|std_msgs/msg/Int32|現在のセット数|

### 提供するサービス

|サービス名|サービス型|内容|
|---|---|---|
|/timer/start|std_srvs/srv/Trigger|タイマーを開始、または一時停止から再開する|
|/timer/pause|std_srvs/srv/Trigger|動作中のタイマーを一時停止する|
|/timer/skip|std_srvs/srv/Trigger|現在のフェーズを終了し、次のフェーズへ進める|
|/timer/reset|std_srvs/srv/Trigger|タイマーを IDLE 状態・1 セット目にリセットする|

### パラメータ

|パラメータ名|型|デフォルト値|内容|
|---|---|---|---|
|work_sec|int|1500|作業時間（秒）。1 以上の整数|
|rest_sec|int|300|休憩時間（秒）。0 以上の整数（0 で休憩なし）|
|total_sets|int|4|総セット数。0 以上の整数（0 で無制限）|
|auto_start|bool|false|true の場合、起動と同時にカウントダウンを開始|

### 動作の補足

- `work_sec` や `rest_sec` に不正な値（0 以下の値や負数など）を指定した場合は、警告ログを出力してデフォルト値で動作します。
- `total_sets` を `0` に設定すると、`/timer/reset` を呼ぶまで無制限に繰り返します。
- 稼働中（`WORK` または `REST`）に `/timer/start` を呼んでも無視され、カウントダウンは継続します。

## テスト

自動テストスクリプトで、ノード起動から各サービス・トピックの状態遷移を検証できます。

```
$ ~/ros2_ws/src/interval_timer/test/test.bash
All tests passed
```

## ライセンス

- このソフトウェアパッケージは、3 条項 BSD ライセンスの下、再頒布および使用が許可されます。
- © 2026 Takuma Suzuki
