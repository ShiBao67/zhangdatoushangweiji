#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
串口设置面板
============
按截图布局实现: 端口选择 / 波特率 / 电机地址 / 校验字节 / 打开按钮

信号:
  - send_requested(bytes): 发送命令 (本面板不使用, 占位保持一致接口)
  - connection_changed(bool): 连接状态变化
  - open_requested(str, int, int): 请求打开串口 (port, baud, addr)
  - close_requested(): 请求关闭串口
  - addr_changed(int): 电机地址变化
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QComboBox,
    QPushButton, QSpinBox, QHBoxLayout
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QFont


class SerialPanel(QGroupBox):
    """串口设置面板"""

    open_requested = pyqtSignal(str, int)   # (port_name, baudrate)
    close_requested = pyqtSignal()
    connection_changed = pyqtSignal(bool)
    addr_changed = pyqtSignal(int)
    log_requested = pyqtSignal(str)

    # 样式表
    _BTN_OPEN_STYLE = """
        QPushButton {
            background-color: #4CAF50; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #43A047; }
        QPushButton:pressed { background-color: #2E7D32; }
    """
    _BTN_CLOSE_STYLE = """
        QPushButton {
            background-color: #F44336; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #E53935; }
        QPushButton:pressed { background-color: #C62828; }
    """

    def __init__(self, parent=None):
        super().__init__("串口设置", parent)
        self._connected = False
        self._init_ui()
        self._refresh_ports()

    def _init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(6)

        # ---- 第 0 行: 串口号 ----
        layout.addWidget(QLabel("端  口:"), 0, 0)
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(140)
        layout.addWidget(self.port_combo, 0, 1)

        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setFixedWidth(50)
        self.refresh_btn.clicked.connect(self._refresh_ports)
        layout.addWidget(self.refresh_btn, 0, 2)

        # ---- 第 1 行: 波特率 ----
        layout.addWidget(QLabel("波特率:"), 1, 0)
        self.baud_combo = QComboBox()
        for b in [9600, 19200, 38400, 57600, 115200, 256000, 512000]:
            self.baud_combo.addItem(str(b), b)
        self.baud_combo.setCurrentText("115200")
        layout.addWidget(self.baud_combo, 1, 1)

        # ---- 第 2 行: 电机地址 ----
        layout.addWidget(QLabel("地  址:"), 2, 0)
        self.addr_spin = QSpinBox()
        self.addr_spin.setRange(0, 255)
        self.addr_spin.setValue(1)
        self.addr_spin.valueChanged.connect(self.addr_changed.emit)
        layout.addWidget(self.addr_spin, 2, 1)

        # ---- 第 3 行: 校验字节 ----
        layout.addWidget(QLabel("校  验:"), 3, 0)
        self.checksum_combo = QComboBox()
        self.checksum_combo.addItem("0x6B", 0x6B)
        self.checksum_combo.setCurrentText("0x6B")
        layout.addWidget(self.checksum_combo, 3, 1)

        # ---- 第 4 行: 打开/关闭按钮 ----
        self.open_btn = QPushButton("打开串口")
        self.open_btn.setStyleSheet(self._BTN_OPEN_STYLE)
        self.open_btn.clicked.connect(self._toggle_connection)
        layout.addWidget(self.open_btn, 4, 0, 1, 3)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _refresh_ports(self):
        """刷新串口列表"""
        self.port_combo.clear()
        try:
            from PyQt5.QtSerialPort import QSerialPortInfo
            for info in QSerialPortInfo.availablePorts():
                desc = f"{info.portName()} - {info.description()}"
                self.port_combo.addItem(desc, info.portName())
        except ImportError:
            self.log_requested.emit("警告: 未安装 PyQt5 串口模块")

    def _toggle_connection(self):
        """切换连接状态"""
        if self._connected:
            self.close_requested.emit()
        else:
            if self.port_combo.count() == 0:
                self.log_requested.emit("错误: 没有可用串口")
                return
            port_name = self.port_combo.currentData()
            baud = self.baud_combo.currentData()
            self.open_requested.emit(port_name, baud)

    def set_connected(self, connected: bool):
        """更新连接状态 UI"""
        self._connected = connected
        if connected:
            self.open_btn.setText("关闭串口")
            self.open_btn.setStyleSheet(self._BTN_CLOSE_STYLE)
            # 禁用配置控件
            for w in [self.port_combo, self.baud_combo,
                      self.refresh_btn, self.checksum_combo]:
                w.setEnabled(False)
        else:
            self.open_btn.setText("打开串口")
            self.open_btn.setStyleSheet(self._BTN_OPEN_STYLE)
            for w in [self.port_combo, self.baud_combo,
                      self.refresh_btn, self.checksum_combo]:
                w.setEnabled(True)
        self.connection_changed.emit(connected)

    @property
    def addr(self) -> int:
        """当前电机地址"""
        return self.addr_spin.value()
