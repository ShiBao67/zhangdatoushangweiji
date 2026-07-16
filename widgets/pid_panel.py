#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PID 参数面板
============
按截图布局实现: Kp/Ki/Kd 输入 + 读取/修改按钮 + 是否存储

注意: Emm_V5 的 PID 参数实际为 4 个:
  - pTkp: 梯形曲线位置环比例系数
  - pBkp: 直通限速位置环比例系数
  - vkp:  速度环比例系数
  - vki:  速度环积分系数
为简化 UI, 截图中显示 Kp/Ki/Kd 三个, 这里实际显示 4 个完整参数。

信号:
  - send_requested(bytes): 请求发送命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QSpinBox, QCheckBox, QHBoxLayout
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

from emm_protocol import EmmV5Protocol


class PidPanel(QGroupBox):
    """PID 参数面板"""

    send_requested = pyqtSignal(bytes)
    log_requested = pyqtSignal(str)

    _BTN_READ_STYLE = """
        QPushButton {
            background-color: #4CAF50; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #43A047; }
        QPushButton:pressed { background-color: #2E7D32; }
    """
    _BTN_WRITE_STYLE = """
        QPushButton {
            background-color: #FF9800; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #FB8C00; }
        QPushButton:pressed { background-color: #EF6C00; }
    """

    def __init__(self, parent=None):
        super().__init__("PID 参数微调", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(6)

        # pTkp (梯形曲线位置环 Kp)
        layout.addWidget(QLabel("pTkp (梯形Kp):"), 0, 0)
        self.pTkp_spin = QSpinBox()
        self.pTkp_spin.setRange(0, 2147483647)
        self.pTkp_spin.setValue(126640)
        layout.addWidget(self.pTkp_spin, 0, 1)

        # pBkp (直通限速位置环 Kp)
        layout.addWidget(QLabel("pBkp (直通Kp):"), 1, 0)
        self.pBkp_spin = QSpinBox()
        self.pBkp_spin.setRange(0, 2147483647)
        self.pBkp_spin.setValue(126640)
        layout.addWidget(self.pBkp_spin, 1, 1)

        # vkp (速度环 Kp)
        layout.addWidget(QLabel("vkp (速度Kp):"), 2, 0)
        self.vkp_spin = QSpinBox()
        self.vkp_spin.setRange(0, 2147483647)
        self.vkp_spin.setValue(15600)
        layout.addWidget(self.vkp_spin, 2, 1)

        # vki (速度环 Ki)
        layout.addWidget(QLabel("vki (速度Ki):"), 3, 0)
        self.vki_spin = QSpinBox()
        self.vki_spin.setRange(0, 2147483647)
        self.vki_spin.setValue(26)
        layout.addWidget(self.vki_spin, 3, 1)

        # 是否存储
        self.save_check = QCheckBox("存储到 Flash (掉电不丢失)")
        self.save_check.setChecked(True)
        layout.addWidget(self.save_check, 4, 0, 1, 2)

        # 按钮
        btn_layout = QHBoxLayout()
        self.read_btn = QPushButton("读取 PID 参数")
        self.read_btn.setStyleSheet(self._BTN_READ_STYLE)
        btn_layout.addWidget(self.read_btn)

        self.write_btn = QPushButton("修改 PID 参数")
        self.write_btn.setStyleSheet(self._BTN_WRITE_STYLE)
        self.write_btn.clicked.connect(self._on_write)
        btn_layout.addWidget(self.write_btn)
        layout.addLayout(btn_layout, 5, 0, 1, 2)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _on_write(self):
        """修改 PID - 由 main.py 注入 addr"""
        pass

    # ========== 命令构建 (供 main.py 调用) ==========

    def build_read_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.read_pid(addr)

    def build_write_cmd(self, addr: int) -> bytes:
        svf = self.save_check.isChecked()
        return EmmV5Protocol.write_pid(
            addr, svf,
            self.pTkp_spin.value(),
            self.pBkp_spin.value(),
            self.vkp_spin.value(),
            self.vki_spin.value())

    # ========== 参数回填 ==========

    def update_from_response(self, pid: dict):
        """从读取响应更新 UI"""
        if 'pTkp' in pid:
            self.pTkp_spin.setValue(pid['pTkp'])
        if 'pBkp' in pid:
            self.pBkp_spin.setValue(pid['pBkp'])
        if 'vkp' in pid:
            self.vkp_spin.setValue(pid['vkp'])
        if 'vki' in pid:
            self.vki_spin.setValue(pid['vki'])
