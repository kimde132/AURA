#!/usr/bin/env python3
import argparse
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage, Image

DEFAULT_SNAPSHOT_DIR = Path(
    '/home/s302/S14P31S302/embedded/plotter_ws/src/plotter_camera/snapshot'
)
FILENAME_RE = re.compile(
    r'^image_(\d+)(?:_depth)?\.(jpg|jpeg|png)$', re.IGNORECASE)


def next_index(snapshot_dir: Path) -> int:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    max_idx = 0
    for entry in snapshot_dir.iterdir():
        m = FILENAME_RE.match(entry.name)
        if m:
            max_idx = max(max_idx, int(m.group(1)))
    return max_idx + 1


class Snap(Node):
    def __init__(self, rgb_topic: str, depth_topic: str,
                 rgb_path: Path, depth_path: Path, depth_vis_path: Path):
        super().__init__('plotter_camera_snap')
        self.rgb_path = rgb_path
        self.depth_path = depth_path
        self.depth_vis_path = depth_vis_path
        self.rgb_done = False
        self.depth_done = False
        self.rgb_sub = self.create_subscription(
            CompressedImage, rgb_topic, self.on_rgb, 1)
        self.depth_sub = self.create_subscription(
            Image, depth_topic, self.on_depth, 1)
        self.get_logger().info(
            f'waiting one frame on {rgb_topic} + {depth_topic} ...')

    @property
    def done(self) -> bool:
        return self.rgb_done and self.depth_done

    def on_rgb(self, msg: CompressedImage):
        if self.rgb_done:
            return
        self.rgb_done = True
        with open(self.rgb_path, 'wb') as f:
            f.write(bytes(msg.data))
        self.get_logger().info(
            f'saved RGB {len(msg.data)} bytes ({msg.format}) to {self.rgb_path}')

    def on_depth(self, msg: Image):
        if self.depth_done:
            return
        if msg.encoding not in ('16UC1', 'mono16'):
            self.get_logger().warn(
                f'unexpected depth encoding {msg.encoding}, skipping')
            return
        arr = np.frombuffer(msg.data, dtype=np.uint16)
        arr = arr.reshape(msg.height, msg.width)
        if not cv2.imwrite(str(self.depth_path), arr):
            self.get_logger().error(f'cv2.imwrite failed for {self.depth_path}')
            return

        valid = arr[arr > 0]
        if valid.size > 0:
            lo, hi = np.percentile(valid, [2, 98])
            norm = np.clip((arr.astype(np.float32) - lo) / max(hi - lo, 1.0), 0, 1)
            norm[arr == 0] = 0
            vis = (norm * 255).astype(np.uint8)
            vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
            vis[arr == 0] = (0, 0, 0)
            cv2.imwrite(str(self.depth_vis_path), vis)
            min_mm, max_mm = int(valid.min()), int(valid.max())
        else:
            min_mm = max_mm = 0

        self.depth_done = True
        self.get_logger().info(
            f'saved DEPTH {msg.width}x{msg.height} ({msg.encoding}) '
            f'range=[{min_mm}..{max_mm}]mm valid={(arr>0).mean()*100:.1f}% '
            f'to {self.depth_path}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rgb-topic', default='/oak/rgb/image_raw/compressed')
    parser.add_argument('--depth-topic', default='/oak/stereo/image_raw')
    parser.add_argument('--dir', default=str(DEFAULT_SNAPSHOT_DIR),
                        help='snapshot directory for auto-numbered filenames')
    args = parser.parse_args()

    snapshot_dir = Path(args.dir)
    idx = next_index(snapshot_dir)
    rgb_path = snapshot_dir / f'image_{idx:03d}.jpg'
    depth_path = snapshot_dir / f'image_{idx:03d}_depth.png'
    depth_vis_path = snapshot_dir / f'image_{idx:03d}_depth_vis.png'

    rclpy.init()
    node = Snap(args.rgb_topic, args.depth_topic,
                rgb_path, depth_path, depth_vis_path)
    while rclpy.ok() and not node.done:
        rclpy.spin_once(node, timeout_sec=1.0)
    node.destroy_node()
    rclpy.shutdown()
    return 0 if node.done else 1


if __name__ == '__main__':
    sys.exit(main())
