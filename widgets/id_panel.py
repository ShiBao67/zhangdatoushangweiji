#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修改驱动 ID 面板
================
按截图布局实现: 当前地址 + 新 ID 输入框 + 是否存储 + 写入按钮

信号:
  - send_requested(bytes): 请求发送修改 ID 命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QSpinBox, QCheckBox
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

from emm_protocol import EmmV5Protocol


class IdPanel(QGroupBox):
    """修改驱动 ID 面板"""

    send_requested = pyqtSignal(bytes)
    log_requested = pyqtSignal(str)

    _BTN_STYLE = """
        QPushButton {
            background-color: #FF9800; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #FB8C00; }
        QPushButton:pressed { background-color: #EF6C00; }
    """

    def __init__(self, parent=None):
        super().__init__("修改驱动 ID", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(6)

        # 新 ID
        layout.addWidget(QLabel("新 ID:"), 0, 0)
        self.id_spin = QSpinBox()
        self.id_spin.setRange(1, 255)
        self.id_spin.setValue(1)
        layout.addWidget(self.id_spin, 0, 1)

        # 是否存储
        self.save_check = QCheckBox("存储到 Flash")
        self.save_check.setChecked(True)
        layout.addWidget(self.save_check, 1, 0, 1, 2)

        # 写入按钮
        self.write_btn = QPushButton("写入并保存 ID 地址")
        self.write_btn.setStyleSheet(self._BTN_STYLE)
        self.write_btn.clicked.connect(self._on_write_clicked)
        layout.addWidget(self.write_btn, 2, 0, 1, 2)

        # 提示
        hint = QLabel("提示: 修改后需重新打开串口, 使用新地址通信")
        hint.setStyleSheet("color: #999999; font-size: 8pt;")
        hint.setWordWrap(True)
        layout.addWidget(hint, 3, 0, 1, 2)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _on_write_clicked(self):
        """发送修改 ID 命令"""
        # addr 由 main.py 注入, 这里通过 send_requested 传出参数
        # 但 send_requested 是 bytes 信号, 需要在这里直接打包
        # 解决方案: 使用一个额外的信号传递 (addr, new_id, svf)
        # 或者由 main.py 提供当前 addr, 这里直接打包
        # 采用方案2: 暴露 build_cmd 方法, main.py 调用
        pass

    def build_cmd(self, current_addr: int) -> bytes:
        """构建修改 ID 命令 (由 main.py 调用)

        Args:
            current_addr: 当前电机地址

        Returns:
            命令字节
        """
        new_id = self.id_spin.value()
        svf = self.save_check.isChecked()
        cmd = EmmV5Protocol.modify_id(current_addr, svf, new_id)
        return cmd
