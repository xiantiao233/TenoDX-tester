import time
from protocols.mai2touch_protocol import Mai2TouchProtocol
from serial_util.serial_manager import SerialManager


def on_touch(touch_state_int):
    """
    接收并处理触摸状态
    touch_state_int 包含了所有触摸点的按压状态 (bitmask)
    """
    # 此处只打印非 0 的情况，具体功能可以在日后拓展
    if touch_state_int > 0:
        print(f"触摸点被按下，当前状态值 (Binary): {bin(touch_state_int)}")


def main():
    # 替换为你实际的串口号 (例如 'COM3' 或 '/dev/ttyUSB0')
    port_name = 'COM3'

    # 1. 初始化串口通讯并连接
    serial_mgr = SerialManager(port=port_name, baudrate=9600)
    if not serial_mgr.connect():
        return

    # 2. 初始化协议解析
    protocol = Mai2TouchProtocol(serial_mgr)
    protocol.on_touch_data_update = on_touch

    # 3. 示例执行流程
    print("正在发送初始化指令...")
    protocol.send_reset()  # RSET
    time.sleep(1)

    print("进入配置模式...")
    protocol.send_halt()  # HALT
    time.sleep(1)

    # 在此处可以进行更复杂的设置，例如 set_ratio, set_sensitivity

    print("退出配置模式，开始接收触摸数据...")
    protocol.send_stat()  # STAT，收到此指令后设备会开始发送触摸数据

    # 保持主线程运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在退出...")
    finally:
        # 清理串口
        serial_mgr.disconnect()


if __name__ == "__main__":
    main()