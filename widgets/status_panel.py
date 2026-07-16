#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统状态面板
============
按截图布局实现: 显示总线电压/相电流/位置/速度/误差/编码器值
              + 标志位指示灯 (使能/到位/堵转/回零中/回零失败)
              + "读取系统状态参数" 按钮

信号:
  - send_requested(bytes): 请求发送命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QFrame, QHBoxLayout, QVBoxLayout
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QFont, QColor


class StatusIndicator(QFrame):
    """状态指示灯: 圆形彩色指示器 + 文字"""

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self._active = False
        self._text = text
        self.setFixedSize(80, 26)
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        self.dot = QLabel("●")
        self.dot.setFixedSize(14, 14)
        self.dot.setAlignment(Qt.AlignCenter)
        self.dot.setStyleSheet("color: #CCCCCC; font-size: 14px;")
        layout.addWidget(self.dot)

        self.label = QLabel(self._text)
        self.label.setStyleSheet("color: #666666; font-size: 9pt;")
        layout.addWidget(self.label)
        layout.addStretch()

    def set_active(self, active: bool, active_color: str = "#00C853"):
        """设置指示灯状态"""
        self._active = active
        if active:
            self.dot.setStyleSheet(
                f"color: {active_color}; font-size: 14px;")
            self.label.setStyleSheet("color: #000000; font-size: 9pt;")
        else:
            self.dot.setStyleSheet("color: #CCCCCC; font-size: 14px;")
            self.label.setStyleSheet("color: #666666; font-size: 9pt;")


class StatusPanel(QGroupBox):
    """系统状态面板"""

    send_requested = pyqtSignal(bytes)
    log_requested = pyqtSignal(str)

    _BTN_READ_STYLE = """
        QPushButton {
            background-color: #1E3A5F; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #2C5282; }
        QPushButton:pressed { background-color: #1A365D; }
    """

    def __init__(self, parent=None):
        super().__init__("读取系统状态", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(4)

        # ---- 第 0 行: 读取按钮 ----
        self.read_btn = QPushButton("读取系统状态参数")
        self.read_btn.setStyleSheet(self._BTN_READ_STYLE)
        self.read_btn.clicked.connect(self._on_read_clicked)
        layout.addWidget(self.read_btn, 0, 0, 1, 4)

        # ---- 数值显示区 ----
        # 第 1-4 行: 两列布局
        # 左列: 电压/电流/编码器
        # 右列: 目标位置/实时位置/速度/误差
        row = 1
        self.lbl_vbus = self._add_value_row(layout, row, 0, "总线电压:")
        self.lbl_tpos = self._add_value_row(layout, row, 2, "目标位置:")
        row += 1
        self.lbl_cpha = self._add_value_row(layout, row, 0, "相 电 流:")
        self.lbl_cpos = self._add_value_row(layout, row, 2, "实时位置:")
        row += 1
        self.lbl_encl = self._add_value_row(layout, row, 0, "编码器值:")
        self.lbl_vel = self._add_value_row(layout, row, 2, "实时转速:")
        row += 1
        self.lbl_perr = self._add_value_row(layout, row, 0, "位置误差:")
        # 右列空 (或放温度)
        self.lbl_temp = self._add_value_row(layout, row, 2, "电机温度:")
        row += 1

        # ---- 标志位指示灯 ----
        indicator_layout = QHBoxLayout()
        indicator_layout.setSpacing(4)

        self.ind_enabled = StatusIndicator("已使能")
        self.ind_in_pos = StatusIndicator("已到位")
        self.ind_stall = StatusIndicator("堵转中")
        self.ind_stall_p = StatusIndicator("堵转保护")
        self.ind_homing = StatusIndicator("回零中")
        self.ind_home_fail = StatusIndicator("回零失败")

        for ind in [self.ind_enabled, self.ind_in_pos,
                    self.ind_stall, self.ind_stall_p,
                    self.ind_homing, self.ind_home_fail]:
            indicator_layout.addWidget(ind)

        layout.addLayout(indicator_layout, row, 0, 1, 4)
        row += 1

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _add_value_row(self, layout: QGridLayout, row: int,
                       col: int, title: str) -> QLabel:
        """添加一行: 标签 + 数值

        Args:
            row, col: 起始位置 (col 会有 col, col+1)
            title: 标签文字

        Returns:
            数值 QLabel (供后续更新)
        """
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #666666;")
        layout.addWidget(lbl_title, row, col)

        lbl_value = QLabel("--")
        lbl_value.setStyleSheet(
            "color: #1E3A5F; font-weight: bold; "
            "font-family: Consolas; background-color: #F5F5F5; "
            "padding: 2px 6px; border: 1px solid #CCCCCC; "
            "border-radius: 2px;")
        lbl_value.setMinimumWidth(90)
        lbl_value.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_value, row, col + 1)
        return lbl_value

    def _on_read_clicked(self):
        """读取按钮点击: 发送读取系统状态命令"""
        from emm_protocol import EmmV5Protocol
        # 使用 0x43+0x7A 一次读取所有状态 (由 main.py 注入 addr)
        # 这里发空 bytes, 由 main.py 处理
        # 实际通过 send_requested 信号传出命令
        pass  # 由 main.py 直接连接读取逻辑

    # ========== 状态更新接口 (供 main.py 调用) ==========

    def update_vbus(self, vbus: float):
        self.lbl_vbus.setText(f"{vbus:.1f} V")

    def update_cpha(self, cpha: int):
        self.lbl_cpha.setText(f"{cpha} mA")

    def update_encl(self, encl: int):
        self.lbl_encl.setText(f"{encl}")

    def update_tpos(self, tpos: float):
        self.lbl_tpos.setText(f"{tpos:.1f}°")

    def update_cpos(self, cpos: float):
        self.lbl_cpos.setText(f"{cpos:.1f}°")

    def update_vel(self, vel: int):
        self.lbl_vel.setText(f"{vel} RPM")

    def update_perr(self, perr: float):
        self.lbl_perr.setText(f"{perr:.2f}°")

    def update_temp(self, temp: int):
        self.lbl_temp.setText(f"{temp}°C")

    def update_flags(self, flags: dict):
        """更新标志位指示灯"""
        self.ind_enabled.set_active(flags.get('enabled', False), "#00C853")
        self.ind_in_pos.set_active(flags.get('in_position', False), "#00C853")
        self.ind_stall.set_active(flags.get('stalling', False), "#FF9800")
        self.ind_stall_p.set_active(
            flags.get('stall_protect', False), "#F44336")
        self.ind_homing.set_active(flags.get('homing', False), "#2196F3")
        self.ind_home_fail.set_active(
            flags.get('homing_failed', False), "#F44336")

    def update_state(self, state: dict):
        """一次性更新所有状态 (从 0x43 系统状态解析)"""
        if 'vbus' in state:
            self.update_vbus(state['vbus'])
        if 'cpha' in state:
            self.update_cpha(state['cpha'])
        if 'encl' in state:
            self.update_encl(state['encl'])
        if 'tpos' in state:
            self.update_tpos(state['tpos'])
        if 'cpos' in state:
            self.update_cpos(state['cpos'])
        if 'vel' in state:
            self.update_vel(state['vel'])
        if 'perr' in state:
            self.update_perr(state['perr'])
        # 标志位
        flags = {}
        for k in ['enabled', 'in_position', 'stalling',
                  'stall_protect', 'homing', 'homing_failed']:
            if k in state:
                flags[k] = state[k]
        if flags:
            self.update_flags(flags)

    def clear_all(self):
        """清空所有显示"""
        for lbl in [self.lbl_vbus, self.lbl_cpha, self.lbl_encl,
                    self.lbl_tpos, self.lbl_cpos, self.lbl_vel,
                    self.lbl_perr, self.lbl_temp]:
            lbl.setText("--")
        self.update_flags({})
