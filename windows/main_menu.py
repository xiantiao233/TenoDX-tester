import tkinter as tk


class MainMenu(tk.Frame):
    def __init__(self, parent, manager):
        super().__init__(parent, bg="#000000")
        self.manager = manager

        self.options = ["按键测试", "触摸测试"]
        self.current_index = 0

        # 菜单容器
        self.menu_container = tk.Frame(self, bg="#000000")

        self.labels = []
        for opt in self.options:
            # 字号缩小为约 1/5 (24 -> 5)
            lbl = tk.Label(
                self.menu_container,
                text=opt,
                fg="#f5f5f5",
                bg="#000000",
                font=("Helvetica", 10, "bold"),
                width=12,
                anchor="w"
            )
            lbl.pack(pady=2)
            self.labels.append(lbl)

        self._update_ui()

        # 监听按键 (Frame本身拥有焦点时才会触发)
        self.bind("<Key>", self._on_key)
        # 监听窗口大小变化以动态计算底部圆心位置
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event=None):
        """计算底部 16:9 圆形的中心点，并将菜单居中于该位置"""
        canvas_w = max(1.0, float(self.winfo_width()))
        canvas_h = max(1.0, float(self.winfo_height()))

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

        # 将计算出的绝对坐标转换为 0~1 的相对坐标用于 place 布局
        relx = circle_center_x / canvas_w
        rely = circle_center_y / canvas_h

        self.menu_container.place(relx=relx, rely=rely, anchor=tk.CENTER)

    def _update_ui(self):
        """更新菜单显示状态，添加 < 符号"""
        for i, lbl in enumerate(self.labels):
            if i == self.current_index:
                lbl.config(text=f"[{self.options[i]}]  <", fg="#00FF00")
            else:
                lbl.config(text=f" {self.options[i]}", fg="#f5f5f5")

    def _on_key(self, event: tk.Event):
        """监听 e(上), c(下), x(确定)"""
        char = event.keysym.lower()
        if char == 'e':
            self._move_up()
        elif char == 'c':
            self._move_down()
        elif char == 'x':
            self._confirm()

    def _move_up(self):
        self.current_index = (self.current_index - 1) % len(self.options)
        self._update_ui()

    def _move_down(self):
        self.current_index = (self.current_index + 1) % len(self.options)
        self._update_ui()

    def _confirm(self):
        selected = self.options[self.current_index]
        if selected == "触摸测试":
            self.manager.switch_to("touch_test")
        elif selected == "按键测试":
            print("按键测试功能待实现...")