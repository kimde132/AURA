import cv2
import os
import time
from datetime import datetime

class VideoRecorder:
    def __init__(self, person_id, output_dir, fps=5):
        self.person_id = person_id
        self.output_dir = output_dir
        self.fps = fps
        self.frames = []
        self.last_capture_time = 0
        self.interval = 1.0 / self.fps
        
        os.makedirs(self.output_dir, exist_ok=True)
        self.filename = os.path.join(
            self.output_dir, 
            f"person_{person_id}_{datetime.now().strftime('%H%M%S')}.mp4"
        )

    def add_frame(self, frame):
        curr_time = time.time()
        if curr_time - self.last_capture_time >= self.interval:
            self.frames.append(frame.copy())
            self.last_capture_time = curr_time

    def save(self):
        if not self.frames:
            return None
        
        h, w, _ = self.frames[0].shape
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.filename, fourcc, self.fps, (w, h))
        
        for f in self.frames:
            out.write(f)
        out.release()
        
        return self.filename

    def cleanup(self):
        if os.path.exists(self.filename):
            os.remove(self.filename)
