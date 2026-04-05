from __future__ import annotations
import math
import tkinter as tk
from dataclasses import dataclass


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


BASE_A1: tuple[tuple[float, float], ...] = ((620, 22), (593, 208), (627, 242), (694, 271), (744, 271), (857, 120),
                                            (751, 59), (691, 37))
BASE_B1: tuple[tuple[float, float], ...] = ((480, 273), (385, 311), (385, 388), (412, 415), (485, 415), (533, 366),
                                            (534, 326))
BASE_D1: tuple[tuple[float, float], ...] = ((472, 19), (498, 199), (540, 156), (583, 199), (608, 21), (547, 16))
BASE_E1: tuple[tuple[float, float], ...] = ((540, 173), (468, 245), (541, 315), (612, 244))
BASE_C1: tuple[tuple[float, float], ...] = ((544, 449), (544, 652), (583, 653), (642, 593), (642, 509), (583, 449))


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


class TouchTestView(tk.Frame):
    def __init__(self, parent, manager):
        super().__init__(parent)
        self.manager = manager
        self.background_color = "#000000"
        self.off_color = "#000066"
        self.on_color = "#660000"
        self.outline_color = "#000000"
        self.label_color = "#f5f5f5"
        self.base_outline_width = 2

        self.configure(bg=self.background_color)

        # ---------------- 1. 先铺设底层：绘图画布 (触摸图区域) ----------------
        self._canvas = tk.Canvas(
            self,
            bg=self.background_color,
            highlightthickness=0,
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        # ---------------- 2. 再盖上顶层：上方 sub-monitor 区域 ----------------
        # 高度大约占据整个 16:9 窗口的 25% (模拟 450/1920 的比例)，因为后创建，所以会在画布上面
        self.sub_monitor_frame = tk.Frame(self, bg="#111111", highlightbackground="#333333", highlightthickness=2)
        self.sub_monitor_frame.place(relx=0, rely=0, relwidth=1.0, relheight=0.25)

        # 左侧：调试信息显示
        self.debug_label = tk.Label(
            self.sub_monitor_frame,
            text="[系统调试信息]\n当前状态: 等待输入...\n触摸连接: 正常",
            bg="#111111", fg="#00FF00", font=("Helvetica", 10), justify="left", anchor="nw"
        )
        self.debug_label.pack(side="left", padx=20, pady=20, fill="both", expand=True)

        # 右侧：嵌套的控制菜单
        self.menu_container = tk.Frame(self.sub_monitor_frame, bg="#111111")
        self.menu_container.pack(side="right", padx=40, pady=20, anchor="e")

        self.options = ["选择设备", "重新连接", "返回主界面"]
        self.current_index = 0
        self.labels = []
        for opt in self.options:
            lbl = tk.Label(
                self.menu_container, text=opt, fg="#f5f5f5", bg="#111111",
                font=("Helvetica", 10, "bold"), width=12, anchor="w"
            )
            lbl.pack(pady=2)
            self.labels.append(lbl)
        self._update_menu_ui()
        # -----------------------------------------------------------

        self._specs = self._build_specs()
        self._items: dict[str, int] = {}
        self._item_labels: dict[str, int] = {}
        self._states: dict[str, bool] = {}

        self._draw()

        # 事件绑定
        self._canvas.bind("<Configure>", self._on_resize)
        self._canvas.bind("<Button-1>", self._on_click)
        # 绑定菜单控制键
        self.bind("<Key>", self._on_key)

    def _update_menu_ui(self):
        """更新顶部嵌套菜单的 UI 状态"""
        for i, lbl in enumerate(self.labels):
            if i == self.current_index:
                lbl.config(text=f"[{self.options[i]}]  <", fg="#00FF00")
            else:
                lbl.config(text=f" {self.options[i]}", fg="#f5f5f5")

    def _on_key(self, event: tk.Event) -> None:
        """监听子菜单的 e(上), c(下), x(确定)"""
        char = event.keysym.lower()
        if char == 'e':
            self.current_index = (self.current_index - 1) % len(self.options)
            self._update_menu_ui()
        elif char == 'c':
            self.current_index = (self.current_index + 1) % len(self.options)
            self._update_menu_ui()
        elif char == 'x':
            selected = self.options[self.current_index]
            if selected == "返回主界面":
                # 重置状态并返回
                self.manager.switch_to("main_menu")
            else:
                # 未实现的功能仅在调试信息中提示
                self.debug_label.config(text=f"[系统调试信息]\n当前状态: 正在执行 {selected}...\n该功能暂未实现。")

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
            self._canvas.coords(self._item_labels[name], label_x, label_y)
            self._canvas.itemconfigure(self._item_labels[name], font=("Helvetica", font_size, "normal"))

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
                font=("simsun", 28, "normal"),
            )
            self._item_labels[name] = label_id
        self._apply_scaled_layout()

    def _on_resize(self, _event: tk.Event) -> None:
        if self._items:
            self._apply_scaled_layout()

    def _on_click(self, event: tk.Event) -> None:
        # 点击时确保本Frame拿回焦点，以保证按键能正常工作
        self.focus_set()
        item_ids = self._canvas.find_overlapping(event.x, event.y, event.x, event.y)
        for clicked in reversed(item_ids):
            for name, polygon_id in self._items.items():
                if polygon_id == clicked:
                    self.toggle(name)
                    # 触发点击时更新调试信息
                    status = "亮起" if self._states[name] else "熄灭"
                    self.debug_label.config(text=f"[系统调试信息]\n最新操作: 点击分区 {name}\n当前状态: {status}")
                    return

    def set_partition(self, name: str, active: bool) -> None:
        if name not in self._items:
            raise KeyError(f"Unknown partition: {name}")
        self._states[name] = active
        self._canvas.itemconfigure(self._items[name], fill=self.on_color if active else self.off_color)

    def toggle(self, name: str) -> None:
        self.set_partition(name, not self._states[name])