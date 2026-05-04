#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from tf_transformations import quaternion_from_euler


class NavigationTimerNode(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        self.get_logger().info("C19XXX Robot Taro")

        # アクションクライアントの作成
        self.action_client = ActionClient(
            self, NavigateToPose, 'navigate_to_pose')

        # 内部状態管理用
        self.goal_handle = None
        self.goal_status = GoalStatus.STATUS_UNKNOWN
        self.distance_remaining = None

        # 自己位置推定結果の取得
        self.sub_amcl = self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.amcl_pose_callback, 10)

        # 10Hz (1秒周期) の監視タイマー
        self.timer = self.create_timer(1.0 / 10, self.loop)

    def set_goals(self, goals):
        self.goals = goals

    def amcl_pose_callback(self, msg):
        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        q = msg.pose.pose.orientation
        _, _, yaw = euler_from_quaternion((q.x, q.y, q.z, q.w))
        degree = math.degrees(yaw)
        self.get_logger().info(
            f'Pose: x={x:.3f}, y={y:.3f}, theta={yaw:.3f} rad ({degree:.1f} deg)')

    def send_goal(self, x, y, yaw):
        self.get_logger().info('Waiting for action server...')
        self.action_client.wait_for_server()

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y

        q = quaternion_from_euler(0, 0, yaw)
        goal.pose.pose.orientation.x = q[0]
        goal.pose.pose.orientation.y = q[1]
        goal.pose.pose.orientation.z = q[2]
        goal.pose.pose.orientation.w = q[3]

        self.get_logger().info(f'Sending goal: x={x}')
        # フィードバックを受け取るための設定を追加
        send_goal_future = self.action_client.send_goal_async(
            goal, feedback_callback=self.feedback_callback)
        send_goal_future.add_done_callback(self.goal_response_callback)

    def feedback_callback(self, feedback_msg):
        """アクションサーバーからの途中経過（フィードバック）を受信"""
        # 残り距離を取得
        self.distance_remaining = feedback_msg.feedback.distance_remaining

    def goal_response_callback(self, future):
        """ゴールが受理されたかの確認"""
        self.goal_handle = future.result()
        if not self.goal_handle.accepted:
            self.get_logger().info('Goal rejected')
        else:
            self.get_logger().info('Goal accepted')

    def loop(self):
        """周期的に実行される制御メイン処理"""
        if self.goal_handle is None:
            self.get_logger().info('Status: Waiting for goal...')
            return

        # 現在のステータスを取得
        status = self.goal_handle.status

        # 進捗情報の表示
        status_text = self.get_status_string(status)
        dist_text = f"{self.distance_remaining:.2f}m" if self.distance_remaining is not None else "Unknown"

        self.get_logger().info(
            f'[Monitor] Status: {status_text}, Remaining: {dist_text}')

        # 完了チェック
        if status in [GoalStatus.STATUS_SUCCEEDED, GoalStatus.STATUS_ABORTED, GoalStatus.STATUS_CANCELED]:
            self.get_logger().info(
                f'Final Result: {status_text}. Shutting down...')
            rclpy.shutdown()

    def get_status_string(self, status):
        """ステータス番号を文字列に変換"""
        if status == GoalStatus.STATUS_EXECUTING:
            return "Executing"
        if status == GoalStatus.STATUS_SUCCEEDED:
            return "Succeeded"
        if status == GoalStatus.STATUS_ABORTED:
            return "Aborted"
        if status == GoalStatus.STATUS_CANCELED:
            return "Canceled"
        return f"Other({status})"


def main(args=None):
    rclpy.init(args=args)
    script_name = os.path.basename(__file__)
    node_name = os.path.splitext(script_name)[0]
    node = NavigationTimerNode(node_name)
    goals =
    [
        [6.5, 0.5, 0.0],
        [5.3, 2.5, 170.0],
        [0, 0, 0.0],
    ]
    node.send_goal(6.5, 0.5, 0.0)  # 地図上のx,y,yaw(ラジアン)

    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
