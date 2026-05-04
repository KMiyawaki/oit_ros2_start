#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf_transformations import euler_from_quaternion


def get_yaw_from_odometry(msg):
    q = msg.pose.pose.orientation
    _, _, yaw = euler_from_quaternion((q.x, q.y, q.z, q.w))
    return yaw


class SimpleMoveNode(Node):
    def __init__(self, node_name):
        # 自分の情報を表示（受講生に書き換えさせる箇所）
        super().__init__(node_name)
        self.get_logger().info("C19XXX Robot Taro")

        # パブリッシャとサブスクライバの設定
        self.pub_vel = self.create_publisher(Twist, 'cmd_vel', 10)
        self.sub_odom = self.create_subscription(
            Odometry, 'odom', self.odom_callback, 10)

        # 内部状態の管理
        self.current_odom = None
        self.start_time = self.get_clock().now()
        self.time_limit = 2.0  # 2秒間前進

        # 10Hz (0.1秒周期) の制御タイマー
        self.timer = self.create_timer(1.0 / 10, self.loop)

    def odom_callback(self, msg):
        """オドメトリを受信したときに呼ばれる"""
        self.current_odom = msg

        # 受信データの表示（デバッグ用）
        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        yaw = get_yaw_from_odometry(msg)
        # self.get_logger().info(
        #     f'Odom: (x={x:.2f}, y={y:.2f}, yaw={math.degrees(yaw):.2f})')

    def loop(self):
        """周期的に実行される制御メイン処理"""
        now = self.get_clock().now()
        elapsed_time = (now - self.start_time).nanoseconds / 1e9

        vel = Twist()

        if elapsed_time < self.time_limit:
            # 時間内であれば前進命令を出す
            vel.linear.x = 0.4
            self.get_logger().info(f'Moving straight: {elapsed_time:.1f}s')
            self.pub_vel.publish(vel)
        else:
            # 時間が過ぎたら停止してタイマーを止める
            vel.linear.x = 0.0
            self.pub_vel.publish(vel)
            self.get_logger().info('Target reached. Stopping.')
            self.timer.cancel()  # タイマー停止
            rclpy.shutdown()  # プログラムを終了させる


def main(args=None):
    rclpy.init(args=args)
    script_name = os.path.basename(__file__)
    node_name = os.path.splitext(script_name)[0]
    node = SimpleMoveNode(node_name)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
