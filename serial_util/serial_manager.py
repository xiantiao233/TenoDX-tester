import serial
import threading


class SerialManager:
    def __init__(self, port, baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.is_running = False
        self.read_thread = None
        self.on_packet_received = None  # 接收到完整数据包时的回调函数

    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            self.is_running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            print(f"[Serial] 成功连接到 {self.port}")
            return True
        except Exception as e:
            print(f"[Serial] 连接失败: {e}")
            return False

    def disconnect(self):
        self.is_running = False
        if self.ser and self.ser.is_open:
            self.ser.close()
        print("[Serial] 已断开连接")

    def write_data(self, data: bytes):
        if self.ser and self.ser.is_open:
            self.ser.write(data)

    def _read_loop(self):
        buffer = bytearray()
        while self.is_running and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    data = self.ser.read(self.ser.in_waiting)
                    buffer.extend(data)

                    # Mai2Touch 设备返回的数据包都以 '(' 开始，')' 结束
                    while b'(' in buffer and b')' in buffer:
                        start_idx = buffer.find(b'(')
                        end_idx = buffer.find(b')', start_idx)

                        if end_idx != -1:
                            # 截取一个完整的数据包
                            packet = buffer[start_idx:end_idx + 1]
                            if self.on_packet_received:
                                self.on_packet_received(packet)
                            # 将处理过的数据移出缓冲区
                            buffer = buffer[end_idx + 1:]
                        else:
                            break
            except Exception as e:
                print(f"[Serial] 读取错误: {e}")
                self.is_running = False
                break