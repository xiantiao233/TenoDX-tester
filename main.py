print("Loading lib")
from windows.window_manager import create_app
from config_util.config_manager import YamlConfig
from collections import Counter

# ====================def========================
# ====================def========================

# ====================Loading config========================
print("Loading config")
config = YamlConfig("config.yml")
touch_map = config.getTouchMap("touchmap")
print("TouchMap")
for k, v in touch_map.items():
    print(f"Key: {k}, Value: {v}")
# ====================Loading app========================

print("Loading app")

app = create_app(fullscreen=False,borderless=False,monitor_index=0)
version = "0.0.1"
print(f"[Version] {version}")

app.run()

print("Loaded app")

input("Press Enter to continue...")