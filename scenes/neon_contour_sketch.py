from pathlib import Path
import numpy as np
import pygame
import cv2


class NeonContourSketchScene:
    native_size = (960, 540)

    def __init__(self, engine):
        self.engine = engine
        self.image_path = None
        self.paths = []
        self.total_points = 0
        self.progress = 0.0
        self.elapsed = 0.0
        self.duration = 18.0
        self._edge = None
        self._outer = None
        self._inner = None
        self._cache_size = None
        path = getattr(engine, "current_image_path", None)
        if path and Path(path).is_file():
            self.load(path)

    @staticmethod
    def nearest_neighbor_paths(contours):
        remaining = [np.asarray(c, dtype=np.int32).reshape(-1, 2) for c in contours if len(c) >= 2]
        if not remaining:
            return []
        first = min(range(len(remaining)), key=lambda i: (int(remaining[i][0, 1]), int(remaining[i][0, 0])))
        current = remaining.pop(first)
        ordered = [current]
        endpoint = current[-1].astype(np.float64)
        while remaining:
            best = None
            best_reverse = False
            best_distance = float("inf")
            for index, candidate in enumerate(remaining):
                start = candidate[0].astype(np.float64)
                end = candidate[-1].astype(np.float64)
                ds = float(np.sum((start - endpoint) ** 2))
                de = float(np.sum((end - endpoint) ** 2))
                if ds < best_distance:
                    best, best_reverse, best_distance = index, False, ds
                if de < best_distance:
                    best, best_reverse, best_distance = index, True, de
            path = remaining.pop(best)
            if best_reverse:
                path = path[::-1].copy()
            ordered.append(path)
            endpoint = path[-1].astype(np.float64)
        return ordered

    def load(self, image):
        path = Path(image).resolve()
        frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError(f"OpenCV could not decode image: {path}")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 70, 160, L2gradient=True)
        contours = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[-2]
        paths = self.nearest_neighbor_paths(contours)
        self.paths = [p for p in paths if len(p) >= 2]
        self.total_points = max(1, sum(len(p) for p in self.paths))
        self._edge = np.zeros_like(edges)
        self._outer = cv2.GaussianBlur(edges, (0, 0), sigmaX=10.0)
        self._inner = cv2.GaussianBlur(edges, (0, 0), sigmaX=2.4)
        self._cache_size = (frame.shape[1], frame.shape[0])
        self.image_path = str(path)
        self.elapsed = 0.0
        self.progress = 0.0
        return self

    def update(self, dt):
        self.elapsed += max(0.0, min(float(dt), 0.05))
        self.progress = min(1.0, self.elapsed / self.duration)

    def draw(self, surface):
        surface.fill((2, 4, 12))
        if self._cache_size is None:
            font = pygame.font.Font(None, 28)
            label = font.render("FOTOĞRAF YÜKLE: NEON CONTOUR SKETCH", True, (95, 205, 230))
            surface.blit(label, label.get_rect(center=surface.get_rect().center))
            return
        width, height = self._cache_size
        budget = int(self.total_points * self.progress)
        drawn = 0
        edge = np.zeros((height, width), dtype=np.uint8)
        for path in self.paths:
            if drawn >= budget:
                break
            count = min(len(path), budget - drawn)
            if count >= 2:
                cv2.polylines(edge, [path[:count].reshape(-1, 1, 2)], False, 255, 1, cv2.LINE_AA)
            drawn += count
        outer = cv2.GaussianBlur(edge, (0, 0), sigmaX=10.0)
        inner = cv2.GaussianBlur(edge, (0, 0), sigmaX=2.4)
        base = np.zeros((height, width, 3), dtype=np.uint8)
        base[:, :, 0] = np.clip(outer * 0.30 + inner * 0.12, 0, 255).astype(np.uint8)
        base[:, :, 1] = np.clip(outer * 0.48 + inner * 0.72, 0, 255).astype(np.uint8)
        base[:, :, 2] = np.clip(outer * 0.95 + inner * 0.92 + edge * 0.25, 0, 255).astype(np.uint8)
        target_w, target_h = surface.get_size()
        scale = min(target_w / width, target_h / height)
        size = (max(1, int(width * scale)), max(1, int(height * scale)))
        image = pygame.image.frombuffer(base.tobytes(), (width, height), "RGB")
        rendered = pygame.transform.smoothscale(image, size)
        surface.blit(rendered, ((target_w - size[0]) // 2, (target_h - size[1]) // 2))
