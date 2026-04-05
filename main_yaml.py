from config_util.config_manager import YamlConfig

# 1. 初始化并加载
config = YamlConfig("config.yml")

# 2. 基础读取测试
print("--- 读取测试 ---")
print("test.a:", config.getString("test.a"))                # 输出: hello world
print("test.max_count:", config.getInt("test.max_count"))   # 输出: 100
print("test.is_enabled:", config.getBool("test.is_enabled"))# 输出: True

# 读取不存在的键，使用默认值
print("test.missing:", config.getString("test.missing", "默认值"))

# 3. 扩展读取器测试
print("\n--- TouchMap 读取测试 ---")
touch_map = config.getTouchMap("touchmap")
print("按顺序排列的 TouchMap:")
for k, v in touch_map.items():
    print(f"Key: {k}, Value: {v}")
# 输出顺序将会是: 0, 2, 10, 33

# 4. 写入与保存测试
print("\n--- 写入测试 ---")
config.set("test.b", "new value")      # 在已有节点下添加
config.set("system.network.port", 8080)# 自动创建中间不存在的 system 和 network 字典节点
config.save()
print("已修改并保存到 config.yml")