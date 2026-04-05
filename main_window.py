from __future__ import annotations

import math
import tkinter as tk
from dataclasses import dataclass

try:
    from screeninfo import get_monitors

    HAS_SCREENINFO = True
except ImportError:
    HAS_SCREENINFO = False


@dataclass(frozen=True)
class PartitionSpec:
    name: str
    points: tuple[tuple[float, float], ...]
    label_pos: tuple[float, float]


DESIGN_WIDTH = 1079.0
DESIGN_HEIGHT = 1093.0
CENTER_X = DESIGN_WIDTH / 2
CENTER_Y = DESIGN_HEIGHT / 2


def _rotate_points(points: tuple[tuple[float, float], ...], steps_45: int) -> tuple[tuple[float, float], ...]:
    angle = math.radians(45 * steps_45)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    rotated: list[tuple[float, float]] = []
    for x, y in points:
        dx = x - CENTER_X
        dy = y - CENTER_Y
        rx = CENTER_X + dx * cos_a - dy * sin_a
        ry = CENTER_Y + dx * sin_a + dy * cos_a
        rotated.append((rx, ry))
    return tuple(rotated)


def _mirror_points_x(points: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float], ...]:
    return tuple((2 * CENTER_X - x, y) for x, y in points)


BASE_A1: tuple[tuple[float, float], ...] = (
    (620, 22), (593, 208), (627, 242), (694, 271),
    (744, 271), (857, 120), (751, 59), (691, 37),
)

BASE_B1: tuple[tuple[float, float], ...] = (
    (480, 273), (385, 311), (385, 388), (412, 415),
    (485, 415), (533, 366), (534, 326),
)

BASE_D1: tuple[tuple[float, float], ...] = (
    (472, 19), (498, 199), (540, 156),
    (583, 199), (608, 21), (547, 16),
)

BASE_E1: tuple[tuple[float, float], ...] = (
    (540, 173), (468, 245), (541, 315), (612, 244),
)

BASE_C1: tuple[tuple[float, float], ...] = (
    (544, 449), (544, 652), (583, 653),
    (642, 593), (642, 509), (583, 449),
)


def _build_partition_points() -> dict[str, tuple[tuple[float, float], ...]]:
    points: dict[str, tuple[tuple[float, float], ...]] = {}
    for i in range(8):
        points[f"A{i + 1}"] = _rotate_points(BASE_A1, i)
        points[f"B{i + 1}"] = _rotate_points(BASE_B1, i)
        points[f"D{i + 1}"] = _rotate_points(BASE_D1, i)
        points[f"E{i + 1}"] = _rotate_points(BASE_E1, i)
    points["C1"] = BASE_C1
    points["C2"] = _mirror_points_x(BASE_C1)
    return points


PARTITION_POINTS: dict[str, tuple[tuple[float, float], ...]] = _build_partition_points()


def _get_max_radius() -> float:
    max_r = 0.0
    for points in PARTITION_POINTS.values():
        for x, y in points:
            r = math.hypot(x - CENTER_X, y - CENTER_Y)
            if r > max_r:
                max_r = r
    return max_r


MAX_RADIUS: float = _get_max_radius()


class MaimaidxWindow:
    def __init__(self, fullscreen: bool = False, borderless: bool = False, monitor_index: int = 0) -> None:
        self.background_color = "#000000"
        self.off_color = "#000066"
        self.on_color = "#660000"
        self.outline_color = "#000000"
        self.label_color = "#f5f5f5"
        self.base_outline_width = 2

        self._root = tk.Tk()
        self._root.title("maimaidx 分区图")
        self._root.configure(bg=self.background_color)

        # --- 屏幕与窗口启动配置 ---
        screen_x, screen_y = 0, 0
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()

        # 尝试获取目标显示器信息
        if HAS_SCREENINFO:
            monitors = get_monitors()
            if 0 <= monitor_index < len(monitors):
                m = monitors[monitor_index]
                screen_x, screen_y = m.x, m.y
                screen_w, screen_h = m.width, m.height
            else:
                print(f"警告: 指定的显示器索引 {monitor_index} 超出范围，回退到主显示器。")
        else:
            if monitor_index != 0:
                print("警告: 未安装 screeninfo 库，多显示器选择不生效。请使用 'pip install screeninfo' 安装。")

        if fullscreen:
            # 铺满目标显示器，实现完美全屏 (规避 tk -fullscreen 偶尔跳回主屏的bug)
            self._root.overrideredirect(True)
            self._root.geometry(f"{screen_w}x{screen_h}+{screen_x}+{screen_y}")
        else:
            if borderless:
                self._root.overrideredirect(True)

            # 窗口模式下，自动计算 16:9 竖屏比例（高度取屏幕高度的85%）
            window_h = int(screen_h * 0.85)
            window_w = int(window_h * 9.0 / 16.0)

            # 居中放置在目标屏幕内
            offset_x = screen_x + (screen_w - window_w) // 2
            offset_y = screen_y + (screen_h - window_h) // 2
            self._root.geometry(f"{window_w}x{window_h}+{offset_x}+{offset_y}")
        # --------------------------

        self._canvas = tk.Canvas(
            self._root,
            bg=self.background_color,
            highlightthickness=0,
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        # 绑定 ESC 退出（无边框和全屏模式必备）
        self._root.bind("<Escape>", lambda e: self._root.destroy())

        self._specs = self._build_specs()
        self._items: dict[str, int] = {}
        self._labels: dict[str, int] = {}
        self._states: dict[str, bool] = {}
        self._draw()
        self._canvas.bind("<Configure>", self._on_resize)

    @staticmethod
    def _flatten_points(points: tuple[tuple[float, float], ...]) -> tuple[float, ...]:
        flattened: list[float] = []
        for x, y in points:
            flattened.extend((x, y))
        return tuple(flattened)

    @staticmethod
    def _polygon_centroid(points: tuple[tuple[float, float], ...]) -> tuple[float, float]:
        if len(points) < 3:
            x_sum = sum(x for x, _ in points)
            y_sum = sum(y for _, y in points)
            count = max(len(points), 1)
            return x_sum / count, y_sum / count

        area_twice = 0.0
        centroid_x = 0.0
        centroid_y = 0.0
        for index, (x1, y1) in enumerate(points):
            x2, y2 = points[(index + 1) % len(points)]
            cross = x1 * y2 - x2 * y1
            area_twice += cross
            centroid_x += (x1 + x2) * cross
            centroid_y += (y1 + y2) * cross
        if area_twice == 0:
            x_sum = sum(x for x, _ in points)
            y_sum = sum(y for _, y in points)
            return x_sum / len(points), y_sum / len(points)
        return centroid_x / (3 * area_twice), centroid_y / (3 * area_twice)

    def _build_specs(self) -> dict[str, PartitionSpec]:
        return {
            name: PartitionSpec(name=name, points=points, label_pos=self._polygon_centroid(points))
            for name, points in PARTITION_POINTS.items()
        }

    def _get_transform(self) -> tuple[float, float, float]:
        canvas_w = max(1.0, float(self._canvas.winfo_width()))
        canvas_h = max(1.0, float(self._canvas.winfo_height()))

        if canvas_w / canvas_h > 9.0 / 16.0:
            rect_h = canvas_h
            rect_w = canvas_h * 9.0 / 16.0
        else:
            rect_w = canvas_w
            rect_h = canvas_w * 16.0 / 9.0

        rect_x = (canvas_w - rect_w) / 2.0
        rect_y = (canvas_h - rect_h) / 2.0

        circle_diameter = rect_w
        circle_center_x = rect_x + rect_w / 2.0
        circle_center_y = rect_y + rect_h - circle_diameter / 2.0

        scale = (circle_diameter / 2.0) / MAX_RADIUS
        offset_x = circle_center_x - CENTER_X * scale
        offset_y = circle_center_y - CENTER_Y * scale

        return scale, offset_x, offset_y

    def _scale_points(self, points: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float], ...]:
        scale, offset_x, offset_y = self._get_transform()
        return tuple((x * scale + offset_x, y * scale + offset_y) for x, y in points)

    def _scale_pos(self, x: float, y: float) -> tuple[float, float]:
        scale, offset_x, offset_y = self._get_transform()
        return x * scale + offset_x, y * scale + offset_y

    def _apply_scaled_layout(self) -> None:
        scale, _, _ = self._get_transform()
        outline_width = max(1, int(round(self.base_outline_width * scale)))
        font_size = max(10, int(round(28 * scale)))
        for name, spec in self._specs.items():
            scaled_points = self._scale_points(spec.points)
            self._canvas.coords(self._items[name], *self._flatten_points(scaled_points))
            self._canvas.itemconfigure(self._items[name], width=outline_width)
            label_x, label_y = self._scale_pos(spec.label_pos[0], spec.label_pos[1])
            self._canvas.coords(self._labels[name], label_x, label_y)
            self._canvas.itemconfigure(self._labels[name], font=("Helvetica", font_size, "normal"))

    def _draw(self) -> None:
        for name, spec in self._specs.items():
            scaled_points = self._scale_points(spec.points)
            item_id = self._canvas.create_polygon(
                *self._flatten_points(scaled_points),
                fill=self.off_color,
                outline=self.outline_color,
                width=self.base_outline_width,
                joinstyle=tk.MITER,
                smooth=False,
            )
            self._items[name] = item_id
            self._states[name] = False
            label_x, label_y = self._scale_pos(spec.label_pos[0], spec.label_pos[1])
            label_id = self._canvas.create_text(
                label_x,
                label_y,
                text=name,
                fill=self.label_color,
                font=("Helvetica", 28, "normal"),
            )
            self._labels[name] = label_id

        self._canvas.bind("<Button-1>", self._on_click)
        self._apply_scaled_layout()

    def _on_resize(self, _event: tk.Event) -> None:
        if self._items:
            self._apply_scaled_layout()

    def _on_click(self, event: tk.Event) -> None:
        item_ids = self._canvas.find_overlapping(event.x, event.y, event.x, event.y)
        for clicked in reversed(item_ids):
            for name, polygon_id in self._items.items():
                if polygon_id == clicked:
                    self.toggle(name)
                    return

    def set_partition(self, name: str, active: bool) -> None:
        if name not in self._items:
            raise KeyError(f"Unknown partition: {name}")
        self._states[name] = active
        self._canvas.itemconfigure(self._items[name], fill=self.on_color if active else self.off_color)

    def light(self, name: str) -> None:
        self.set_partition(name, True)

    def light_partition(self, name: str) -> None:
        self.light(name)

    def dim(self, name: str) -> None:
        self.set_partition(name, False)

    def extinguish_partition(self, name: str) -> None:
        self.dim(name)

    def toggle(self, name: str) -> None:
        self.set_partition(name, not self._states[name])

    def set_many(self, names: list[str] | tuple[str, ...], active: bool = True) -> None:
        for name in names:
            self.set_partition(name, active)

    def all_on(self) -> None:
        self.set_many(list(self._items), True)

    def all_off(self) -> None:
        self.set_many(list(self._items), False)

    def get_state(self, name: str) -> bool:
        if name not in self._states:
            raise KeyError(f"Unknown partition: {name}")
        return self._states[name]

    @property
    def partitions(self) -> tuple[str, ...]:
        return tuple(self._items)

    def run(self) -> None:
        self._root.mainloop()

    def show(self) -> None:
        self.run()

    def set_color(self, name: str, color: str) -> None:
        """
        单独将某个分区设置为特定颜色。
        :param name: 分区名称 (例如 'A1', 'C1')
        :param color: 颜色代码 (例如 '#FF0000', 'red', '#00FF00')
        """
        if name not in self._items:
            raise KeyError(f"Unknown partition: {name}")
        self._canvas.itemconfigure(self._items[name], fill=color)

    def set_theme_colors(self, on_color: str | None = None, off_color: str | None = None,
                         bg_color: str | None = None) -> None:
        """
        动态修改全局的主题颜色，并立即刷新显示。
        :param on_color: 激活(亮起)时的颜色
        :param off_color: 未激活(熄灭)时的颜色
        :param bg_color: 窗口及画布的背景颜色
        """
        if bg_color is not None:
            self.background_color = bg_color
            self._root.configure(bg=self.background_color)
            self._canvas.configure(bg=self.background_color)

        if on_color is not None:
            self.on_color = on_color

        if off_color is not None:
            self.off_color = off_color

        # 刷新所有现有的分区以应用新的 on/off 颜色
        for partition_name, active in self._states.items():
            self._canvas.itemconfigure(
                self._items[partition_name],
                fill=self.on_color if active else self.off_color
            )


def create_maimaidx_window(
        fullscreen: bool = False,
        borderless: bool = False,
        monitor_index: int = 0
) -> MaimaidxWindow:
    return MaimaidxWindow(fullscreen=fullscreen, borderless=borderless, monitor_index=monitor_index)


if __name__ == "__main__":
    # 在这里调整你的启动配置：
    # fullscreen:    是否全屏 (True 会强制占满指定屏幕，自动忽略 borderless)
    # borderless:    是否无边框模式
    # monitor_index: 0 是主显示器, 1 是副显示器, 2 是第三显示器...以此类推
    window = create_maimaidx_window(
        fullscreen=False,
        borderless=False,
        monitor_index=0
    )
    window.run()