import yaml
import os


class YamlConfig:
    def __init__(self, filepath):
        """初始化并加载配置文件"""
        self.filepath = filepath
        self.config = {}
        self.load()

    def load(self):
        """从文件加载 YAML 数据"""
        if os.path.exists(self.filepath):
            with open(self.filepath, 'r', encoding='utf-8') as f:
                # safe_load 更安全，避免执行恶意代码
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {}

    def save(self):
        """将当前内存中的配置写回 YAML 文件"""
        # allow_unicode=True 保证中文正常显示，不被转义
        # default_flow_style=False 保证输出为标准的块状 YAML 格式
        with open(self.filepath, 'w', encoding='utf-8') as f:
            yaml.safe_dump(self.config, f, allow_unicode=True, default_flow_style=False)

    def _get_node(self, path):
        """内部方法：通过 'a.b.c' 的路径获取节点"""
        if not path:
            return self.config

        keys = path.split('.')
        curr = self.config
        for k in keys:
            if isinstance(curr, dict) and k in curr:
                curr = curr[k]
            else:
                return None
        return curr

    def _set_node(self, path, value):
        """内部方法：通过 'a.b.c' 的路径设置节点，如果中间节点不存在则自动创建"""
        keys = path.split('.')
        curr = self.config

        # 遍历除了最后一个节点之外的所有中间节点
        for k in keys[:-1]:
            if k not in curr or not isinstance(curr[k], dict):
                curr[k] = {}
            curr = curr[k]

        # 设置最终的值
        curr[keys[-1]] = value

    # ================= 基础读取 =================

    def getString(self, path, default=""):
        val = self._get_node(path)
        return str(val) if val is not None else default

    def getInt(self, path, default=0):
        val = self._get_node(path)
        if val is None:
            return default
        try:
            return int(val)
        except (ValueError, TypeError):
            return default

    def getBool(self, path, default=False):
        val = self._get_node(path)
        if val is None:
            return default
        if isinstance(val, str):
            # 兼容 yaml 中写成字符串形式的布尔值
            return val.lower() in ('true', 'yes', '1', 'on', 'y')
        return bool(val)

    # ================= 基础写入 =================

    def set(self, path, value):
        """统一的设置方法，设置后需要手动调用 save() 才会落盘"""
        self._set_node(path, value)

    # ================= 扩展读取器 =================

    def getTouchMap(self, path="touchmap"):
        """
        读取特定路径下的子键，将其按键名顺序（转为数字比较）放入 Map 并返回。
        Python 3.7+ 的标准字典默认是有序的（记录插入顺序）。
        """
        val = self._get_node(path)
        if not isinstance(val, dict):
            return {}

        sorted_map = {}
        # 尝试将键解析为整数进行排序，这样 '2' 会排在 '10' 前面
        try:
            # 键可能是字符串（如 '0', '1'），将其转为整型用于排序对比
            sorted_keys = sorted(val.keys(), key=lambda x: int(x))
        except ValueError:
            # 如果键包含了无法转为数字的字符，则退化为普通字符串排序
            sorted_keys = sorted(val.keys())

        for k in sorted_keys:
            sorted_map[k] = val[k]

        return sorted_map