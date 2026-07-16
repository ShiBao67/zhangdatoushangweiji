#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
串口通信工作器
==============
封装 QSerialPort，实现异步读写、连接管理、TX/RX 日志信号。
采用 Qt 事件驱动模型，无需额外线程，串口数据接收不阻塞 UI。

信号:
  - data_received(bytes): 收到完整帧
  - connection_changed(bool): 连接状态变化
  - log_requested(str, str): 日志事件 (level, message)
  - error_occurred(str): 错误信息
"""

from PyQt5.QtCore import QObject, pyqtSignal, QTimer
from PyQt5.QtSerialPort import QSerialPort, QSerialPortInfo


class SerialWorker(QObject):
    """串口工作器"""

    # 信号定义
    data_received = pyqtSignal(bytes)       # 收到数据帧
    connection_changed = pyqtSignal(bool)   # 连接状态变化
    log_requested = pyqtSignal(str, str)    # 日志 (level, message)
    error_occurred = pyqtSignal(str)        # 错误

    def __init__(self, parent=None):
        super().__init__(parent)
        self.serial = QSerialPort()
        self._rx_buffer = bytearray()

        # 连接信号
        self.serial.readyRead.connect(self._on_ready_read)
        self.serial.errorOccurred.connect(self._on_error)

        # 帧结束字节: 0x6B
        self._frame_end = 0x6B
        # 帧间隔超时 (ms): 收到 0x6B 后等待此时间无新数据则视为一帧结束
        self._frame_timeout_ms = 30
        self._frame_timer = QTimer()
        self._frame_timer.setSingleShot(True)
        self._frame_timer.timeout.connect(self._emit_frame)

    # ========== 连接管理 ==========

    def open(self, port_name: str, baudrate: int) -> bool:
        """打开串口

        Args:
            port_name: 串口名 (如 "COM3")
            baudrate: 波特率 (如 115200)

        Returns:
            bool: 是否成功打开
        """
        if self.serial.isOpen():
            self.serial.close()

        self.serial.setPortName(port_name)
        self.serial.setBaudRate(baudrate)
        self.serial.setDataBits(QSerialPort.Data8)
        self.serial.setParity(QSerialPort.NoParity)
        self.serial.setStopBits(QSerialPort.OneStop)
        self.serial.setFlowControl(QSerialPort.NoFlowControl)

        if not self.serial.open(QSerialPort.ReadWrite):
            err = self.serial.errorString()
            self.error_occurred.emit(f"打开串口失败: {err}")
            self.log_requested.emit("ERROR", f"打开串口失败: {err}")
            return False

        self.log_requested.emit("INFO",
            f"串口已打开: {port_name} @ {baudrate}bps")
        self.connection_changed.emit(True)
        return True

    def close(self):
        """关闭串口"""
        if self.serial.isOpen():
            port_name = self.serial.portName()
            self.serial.close()
            self._rx_buffer.clear()
            self.log_requested.emit("INFO", f"串口已关闭: {port_name}")
            self.connection_changed.emit(False)

    def is_open(self) -> bool:
        """是否已打开"""
        return self.serial.isOpen()

    @staticmethod
    def list_ports() -> list:
        """列出所有可用串口

        Returns:
            list of (port_name, description)
        """
        ports = []
        for info in QSerialPortInfo.availablePorts():
            ports.append((info.portName(), info.description()))
        return ports

    # ========== 数据发送 ==========

    def send(self, data: bytes) -> bool:
        """发送数据到串口

        Args:
            data: 字节数据

        Returns:
            bool: 是否成功发送
        """
        if not self.serial.isOpen():
            self.error_occurred.emit("串口未打开, 无法发送")
            return False

        # 记录 TX 日志
        hex_str = ' '.join(f'{b:02X}' for b in data)
        self.log_requested.emit("TX", hex_str)

        written = self.serial.write(data)
        if written == -1:
            self.error_occurred.emit("串口写入失败")
            return False
        self.serial.flush()
        return True

    # ========== 数据接收 (事件驱动) ==========

    def _on_ready_read(self):
        """QSerialPort readyRead 信号回调"""
        if not self.serial.isOpen():
            return

        # 读取所有可用数据
        while self.serial.bytesAvailable():
            chunk = bytes(self.serial.readAll())
            if not chunk:
                break
            self._rx_buffer.extend(chunk)

        # 启动帧间隔定时器 (等待更多数据或帧结束)
        self._frame_timer.start(self._frame_timeout_ms)

        # 立即检查是否已有完整帧 (包含 0x6B)
        self._try_split_frames()

    def _try_split_frames(self):
        """尝试从缓冲区中切分出完整帧"""
        while True:
            # 查找 0x6B 校验字节
            idx = self._rx_buffer.find(self._frame_end)
            if idx == -1:
                break
            # 提取一帧 (包含 0x6B)
            frame = bytes(self._rx_buffer[:idx + 1])
            del self._rx_buffer[:idx + 1]
            if len(frame) >= 3:  # 最小帧长: addr+func+0x6B
                # 记录 RX 日志
                hex_str = ' '.join(f'{b:02X}' for b in frame)
                self.log_requested.emit("RX", hex_str)
                # 发出数据帧信号
                self.data_received.emit(frame)

    def _emit_frame(self):
        """帧超时回调: 强制发出当前缓冲区内容"""
        if self._rx_buffer:
            frame = bytes(self._rx_buffer)
            self._rx_buffer.clear()
            hex_str = ' '.join(f'{b:02X}' for b in frame)
            self.log_requested.emit("RX", hex_str)
            self.data_received.emit(frame)

    # ========== 错误处理 ==========

    def _on_error(self, error):
        """QSerialPort errorOccurred 信号回调"""
        if error == QSerialPort.NoError:
            return
        err_str = self.serial.errorString()
        self.log_requested.emit("ERROR", f"串口错误: {err_str}")
        if error in (QSerialPort.ResourceError,
                     QSerialPort.PermissionError,
                     QSerialPort.DeviceNotFoundError):
            # 严重错误, 关闭串口
            self.close()
