from math import expm1, isfinite, pi, sin

type Point = tuple[float, float]
type Bounds = tuple[float, float, float, float]


def world_to_screen(point: Point, center: Point, viewport: Point, zoom: float) -> Point:
    return ((point[0] - center[0]) * zoom + viewport[0] / 2,
            (point[1] - center[1]) * zoom + viewport[1] / 2)


def screen_to_world(point: Point, center: Point, viewport: Point, zoom: float) -> Point:
    return ((point[0] - viewport[0] / 2) / zoom + center[0],
            (point[1] - viewport[1] / 2) / zoom + center[1])


class Camera:
    """Track world-pixel coordinates inside (left, top, width, height)."""

    ZOOM_STEPS = (0.5, 1.0, 1.5, 2.0, 3.0)

    def __init__(self, bounds: Bounds, viewport: Point, *, smoothing: float = 8.0) -> None:
        x, y, width, height = bounds
        if not all(map(isfinite, (*bounds, *viewport))) or min(width, height, *viewport) <= 0:
            raise ValueError("Bounds and viewport must have finite coordinates and positive dimensions")
        if not isfinite(smoothing) or smoothing < 0:
            raise ValueError("Camera smoothing must be finite and nonnegative")
        self.bounds = bounds
        self.viewport = viewport
        self.smoothing = smoothing
        self._zoom_index = self.ZOOM_STEPS.index(1.0)
        self._center = (x + width / 2, y + height / 2)
        self._shake_amplitude = self._shake_duration = self._shake_time = 0.0

    @property
    def zoom(self) -> float:
        return self.ZOOM_STEPS[self._zoom_index]

    def _clamp(self, point: Point) -> Point:
        def axis(value: float, start: float, size: float, pixels: float) -> float:
            margin = min(size / 2, pixels / (2 * self.zoom))
            return min(start + size - margin, max(start + margin, value))

        x, y, width, height = self.bounds
        return axis(point[0], x, width, self.viewport[0]), axis(point[1], y, height, self.viewport[1])

    @property
    def center(self) -> Point:
        if self._shake_time >= self._shake_duration:
            return self._center
        amplitude = self._shake_amplitude * (1 - self._shake_time / self._shake_duration) / self.zoom
        phase = 2 * pi * self._shake_time
        return self._clamp((self._center[0] + amplitude * sin(17 * phase),
                            self._center[1] + amplitude * sin(23 * phase)))

    def step_zoom(self, steps: int) -> None:
        self._zoom_index = max(0, min(len(self.ZOOM_STEPS) - 1, self._zoom_index + steps))
        self._center = self._clamp(self._center)

    def shake(self, pixels: float, seconds: float) -> None:
        if not all(map(isfinite, (pixels, seconds))) or min(pixels, seconds) < 0:
            raise ValueError("Shake amplitude and duration must be finite and nonnegative")
        self._shake_amplitude, self._shake_duration, self._shake_time = pixels, seconds, 0.0

    def follow(self, target: Point, seconds: float) -> None:
        if not all(map(isfinite, (*target, seconds))) or seconds < 0:
            raise ValueError("Target and elapsed time must be finite and elapsed time nonnegative")
        self._shake_time = min(self._shake_duration, self._shake_time + seconds)
        x, y = self._center
        tx, ty = self._clamp(target)
        blend = -expm1(-self.smoothing * seconds) if self.smoothing else 1.0
        self._center = x + (tx - x) * blend, y + (ty - y) * blend

    def world_to_screen(self, point: Point) -> Point:
        return world_to_screen(point, self.center, self.viewport, self.zoom)

    def screen_to_world(self, point: Point) -> Point:
        return screen_to_world(point, self.center, self.viewport, self.zoom)
