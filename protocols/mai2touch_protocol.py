class Mai2TouchProtocol:
    def __init__(self, serial_manager):
        self.serial_manager = serial_manager
        # 绑定串口收到数据时的回调
        self.serial_manager.on_packet_received = self._handle_raw_packet
        # 供上位机应用注册的回调
        self.on_touch_data_update = None

    def _send_command(self, cmd_str: str):
        # 主机发送的数据包以 '{' 开始，'}' 结束
        packet = f"{{{cmd_str}}}".encode('ascii')
        self.serial_manager.write_data(packet)

    def send_reset(self):
        """发送初始化指令 (RSET)"""
        self._send_command("RSET")

    def send_halt(self):
        """进入配置模式，停止发送触摸数据 (HALT)"""
        self._send_command("HALT")

    def send_stat(self):
        """退出配置模式，开始发送触摸数据 (STAT)"""
        self._send_command("STAT")

    def set_ratio(self, player: str, sensor: int, ratio: int):
        """
        设置触控板 Ratio
        :param player: 'L' 或 'R' (1P/2P)
        :param sensor: 触摸点序号 (例如 A1=0x41=65)
        :param ratio: 目标值
        """
        packet = bytearray([ord('{'), ord(player), sensor, ord('r'), ratio, ord('}')])
        self.serial_manager.write_data(packet)

    def set_sensitivity(self, player: str, sensor: int, sens: int):
        """
        设置触控板 Sensitivity
        :param player: 'L' 或 'R' (1P/2P)
        :param sensor: 触摸点序号
        :param sens: 目标敏感度值
        """
        packet = bytearray([ord('{'), ord(player), sensor, ord('k'), sens, ord('}')])
        self.serial_manager.write_data(packet)

    def _handle_raw_packet(self, packet: bytes):
        """处理设备返回的 (...) 格式数据包"""
        # 如果是触摸数据，包含首尾括号加上7个字节的数据，总长度应为 9
        if len(packet) == 9:
            # 提取中间的 7 个 byte
            touch_bytes = packet[1:8]
            self._parse_touch_data(touch_bytes)
        # 如果是设备回复的配置确认，长度通常为 6 字节，如 (LAr2)
        elif len(packet) == 6:
            print(f"[Protocol] 收到配置确认: {packet.decode('ascii', errors='ignore')}")
        else:
            print(f"[Protocol] 收到未知或错误长度数据: {packet}")

    def _parse_touch_data(self, touch_bytes: bytes):
        """
        解析触摸数据
        每个 byte 值用二进制低 5 位 bit 存储，二进制存储从低到高
        """
        touch_state = 0
        for i in range(7):
            # 将 5 bits 提取出来并移位组合
            val = touch_bytes[i] & 0b11111
            touch_state |= (val << (i * 5))

        # 触发上位机回调
        if self.on_touch_data_update:
            self.on_touch_data_update(touch_state)