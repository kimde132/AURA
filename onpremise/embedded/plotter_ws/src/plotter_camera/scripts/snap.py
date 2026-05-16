#!/usr/bin/env python3
"""One-shot OAK-D RGB snapshot to <dir>/<ts>.jpeg."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage

DEFAULT_SNAPSHOT_DIR = Path(
    '/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/plotter_camera/snapshot'
)


def make_timestamp() -> str:
    return datetime.now().strftime('%Y%m%d%H%M%S')


class Snap(Node):
    def __init__(self, rgb_topic: str, rgb_path: Path):
        super().__init__('plotter_camera_snap')
        self.rgb_path = rgb_path
        self.done = False
        self.create_subscription(CompressedImage, rgb_topic, self.on_rgb, 1)
        self.get_logger().info(f'waiting one frame on {rgb_topic} ...')

    def on_rgb(self, msg: CompressedImage):
        if self.done:
            return
        self.done = True
        with open(self.rgb_path, 'wb') as f:
            f.write(bytes(msg.data))
        self.get_logger().info(
            f'saved RGB {len(msg.data)} bytes ({msg.format}) to {self.rgb_path}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rgb-topic', default='/oak/rgb/image_raw/compressed')
    parser.add_argument('--dir', default=str(DEFAULT_SNAPSHOT_DIR),
                        help='snapshot directory')
    args = parser.parse_args()

    snapshot_dir = Path(args.dir)
    snapshot_dir.mkdir(parents=True, exist_ok=True)

    ts = make_timestamp()
    rgb_path = snapshot_dir / f'{ts}.jpeg'

    rclpy.init()
    node = Snap(args.rgb_topic, rgb_path)
    while rclpy.ok() and not node.done:
        rclpy.spin_once(node, timeout_sec=1.0)
    node.destroy_node()
    rclpy.shutdown()
    return 0 if node.done else 1


if __name__ == '__main__':
    sys.exit(main())
