import tkinter as tk
from .main_menu import MainMenu
from .touch_test import TouchTestView

try:
    from screeninfo import get_monitors

    HAS_SCREENINFO = True
except ImportError:
    HAS_SCREENINFO = False


class WindowManager:
    def __init__(self, fullscreen: bool = False, borderless: bool = False, monitor_index: int = 0):
        self.root = tk.Tk()
        self.root.title("测试程序")
        self.root.configure(bg="#000000")

        # --- 屏幕与窗口启动配置 ---
        screen_x, screen_y = 0, 0
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        if HAS_SCREENINFO:
            monitors = get_monitors()
            if 0 <= monitor_index < len(monitors):
                m = monitors[monitor_index]
                screen_x, screen_y = m.x, m.y
                screen_w, screen_h = m.width, m.height

        if fullscreen:
            self.root.overrideredirect(True)
            self.root.geometry(f"{screen_w}x{screen_h}+{screen_x}+{screen_y}")
        else:
            if borderless:
                self.root.overrideredirect(True)
            window_h = int(screen_h * 0.85)
            window_w = int(window_h * 9.0 / 16.0)
            offset_x = screen_x + (screen_w - window_w) // 2
            offset_y = screen_y + (screen_h - window_h) // 2
            self.root.geometry(f"{window_w}x{window_h}+{offset_x}+{offset_y}")

        # 绑定全局 ESC 退出
        self.root.bind("<Escape>", lambda e: self.root.destroy())

        # 注册所有视图 (Frames)
        self.views = {
            "main_menu": MainMenu(self.root, self),
            "touch_test": TouchTestView(self.root, self)
        }

        self.current_view = None
        self.switch_to("main_menu")

    def switch_to(self, view_name: str):
        """切换到指定的视图"""
        if self.current_view is not None:
            self.current_view.pack_forget()

        self.current_view = self.views[view_name]
        self.current_view.pack(fill=tk.BOTH, expand=True)
        # 强制获取焦点，确保键盘监听仅在当前激活且聚焦的Frame中生效
        self.current_view.focus_set()

    def run(self):
        """暴露启动方法"""
        self.root.mainloop()


def create_app(fullscreen: bool = False, borderless: bool = False, monitor_index: int = 0) -> WindowManager:
    """提供给外部调用的工厂函数"""
    return WindowManager(fullscreen, borderless, monitor_index)