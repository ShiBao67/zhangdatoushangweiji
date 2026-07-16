#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
运动控制面板
============
按截图布局实现:
  - 使能/关闭按钮
  - 速度模式 (方向/速度/加速度/发送)
  - 位置模式 (方向/速度/加速度/脉冲数/raf 0-1-2/同步标志/发送)
  - 底部快捷按钮 (清零/立即停止/解除堵转/触发同步运动)

信号:
  - send_requested(bytes): 请求发送命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QSpinBox, QComboBox, QCheckBox, QRadioButton,
    QButtonGroup, QHBoxLayout, QVBoxLayout, QFrame
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

from emm_protocol import EmmV5Protocol


class MotionPanel(QGroupBox):
    """运动控制面板"""

    send_requested = pyqtSignal(bytes)
    log_requested = pyqtSignal(str)

    _BTN_ENABLE_STYLE = """
        QPushButton {
            background-color: #4CAF50; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #43A047; }
        QPushButton:pressed { background-color: #2E7D32; }
    """
    _BTN_DISABLE_STYLE = """
        QPushButton {
            background-color: #9E9E9E; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #757575; }
        QPushButton:pressed { background-color: #616161; }
    """
    _BTN_SEND_STYLE = """
        QPushButton {
            background-color: #1E3A5F; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #2C5282; }
        QPushButton:pressed { background-color: #1A365D; }
    """
    _BTN_STOP_STYLE = """
        QPushButton {
            background-color: #F44336; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #E53935; }
        QPushButton:pressed { background-color: #C62828; }
    """
    _BTN_WARN_STYLE = """
        QPushButton {
            background-color: #FF9800; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #FB8C00; }
        QPushButton:pressed { background-color: #EF6C00; }
    """
    _BTN_SYNC_STYLE = """
        QPushButton {
            background-color: #9C27B0; color: white;
            font-weight: bold; border: none; padding: 6px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #8E24AA; }
        QPushButton:pressed { background-color: #7B1FA2; }
    """

    def __init__(self, parent=None):
        super().__init__("运动控制", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setSpacing(8)

        # ---- 使能/关闭 ----
        enable_layout = QHBoxLayout()
        self.enable_btn = QPushButton("驱动板使能")
        self.enable_btn.setStyleSheet(self._BTN_ENABLE_STYLE)
        self.enable_btn.clicked.connect(self._on_enable)
        enable_layout.addWidget(self.enable_btn)

        self.disable_btn = QPushButton("关闭驱动")
        self.disable_btn.setStyleSheet(self._BTN_DISABLE_STYLE)
        self.disable_btn.clicked.connect(self._on_disable)
        enable_layout.addWidget(self.disable_btn)
        layout.addLayout(enable_layout)

        # ---- 速度模式区 ----
        vel_group = QGroupBox("速度模式")
        vel_layout = QGridLayout(vel_group)
        vel_layout.setHorizontalSpacing(6)
        vel_layout.setVerticalSpacing(4)

        vel_layout.addWidget(QLabel("方  向:"), 0, 0)
        self.vel_dir_combo = QComboBox()
        self.vel_dir_combo.addItem("CW (顺时针)", 0)
        self.vel_dir_combo.addItem("CCW (逆时针)", 1)
        vel_layout.addWidget(self.vel_dir_combo, 0, 1)

        vel_layout.addWidget(QLabel("速  度:"), 0, 2)
        self.vel_speed_spin = QSpinBox()
        self.vel_speed_spin.setRange(0, 3000)
        self.vel_speed_spin.setValue(500)
        self.vel_speed_spin.setSuffix(" RPM")
        vel_layout.addWidget(self.vel_speed_spin, 0, 3)

        vel_layout.addWidget(QLabel("加速度:"), 1, 0)
        self.vel_acc_spin = QSpinBox()
        self.vel_acc_spin.setRange(0, 255)
        self.vel_acc_spin.setValue(50)
        vel_layout.addWidget(self.vel_acc_spin, 1, 1)

        self.vel_send_btn = QPushButton("发送速度指令")
        self.vel_send_btn.setStyleSheet(self._BTN_SEND_STYLE)
        self.vel_send_btn.clicked.connect(self._on_send_vel)
        vel_layout.addWidget(self.vel_send_btn, 1, 2, 1, 2)

        layout.addWidget(vel_group)

        # ---- 位置模式区 ----
        pos_group = QGroupBox("位置模式")
        pos_layout = QGridLayout(pos_group)
        pos_layout.setHorizontalSpacing(6)
        pos_layout.setVerticalSpacing(4)

        pos_layout.addWidget(QLabel("方  向:"), 0, 0)
        self.pos_dir_combo = QComboBox()
        self.pos_dir_combo.addItem("CW (顺时针)", 0)
        self.pos_dir_combo.addItem("CCW (逆时针)", 1)
        pos_layout.addWidget(self.pos_dir_combo, 0, 1)

        pos_layout.addWidget(QLabel("速  度:"), 0, 2)
        self.pos_speed_spin = QSpinBox()
        self.pos_speed_spin.setRange(0, 3000)
        self.pos_speed_spin.setValue(500)
        self.pos_speed_spin.setSuffix(" RPM")
        pos_layout.addWidget(self.pos_speed_spin, 0, 3)

        pos_layout.addWidget(QLabel("加速度:"), 1, 0)
        self.pos_acc_spin = QSpinBox()
        self.pos_acc_spin.setRange(0, 255)
        self.pos_acc_spin.setValue(50)
        pos_layout.addWidget(self.pos_acc_spin, 1, 1)

        pos_layout.addWidget(QLabel("脉冲数:"), 1, 2)
        self.pos_pulses_spin = QSpinBox()
        self.pos_pulses_spin.setRange(-99999999, 99999999)
        self.pos_pulses_spin.setValue(3200)
        pos_layout.addWidget(self.pos_pulses_spin, 1, 3)

        # 运动模式 raf
        pos_layout.addWidget(QLabel("运动模式:"), 2, 0)
        raf_layout = QHBoxLayout()
        self.raf_group = QButtonGroup(self)
        self.raf_abs_btn = QRadioButton("绝对位置")
        self.raf_rel_cur_btn = QRadioButton("相对当前位置")
        self.raf_rel_last_btn = QRadioButton("相对上次目标")
        self.raf_rel_cur_btn.setChecked(True)  # 默认 raf=2 (最常用)
        self.raf_group.addButton(self.raf_abs_btn, 1)
        self.raf_group.addButton(self.raf_rel_cur_btn, 2)
        self.raf_group.addButton(self.raf_rel_last_btn, 0)
        raf_layout.addWidget(self.raf_abs_btn)
        raf_layout.addWidget(self.raf_rel_cur_btn)
        raf_layout.addWidget(self.raf_rel_last_btn)
        pos_layout.addLayout(raf_layout, 2, 1, 1, 3)

        # 多机同步标志
        self.pos_sync_check = QCheckBox("多机同步标志 (勾选后等待触发)")
        pos_layout.addWidget(self.pos_sync_check, 3, 0, 1, 4)

        # 同步运动流程提示
        sync_hint = QLabel(
            "同步流程: 勾选↑ → 选电机1发指令 → 选电机2发指令 → "
            "地址选0 → 点[触发多机同步运动]"
        )
        sync_hint.setStyleSheet(
            "color: #9C27B0; font-size: 8pt; "
            "background-color: #F3E5F5; padding: 3px; border-radius: 3px;"
        )
        sync_hint.setWordWrap(True)
        pos_layout.addWidget(sync_hint, 4, 0, 1, 4)

        # 发送按钮
        self.pos_send_btn = QPushButton("发送位置指令")
        self.pos_send_btn.setStyleSheet(self._BTN_SEND_STYLE)
        self.pos_send_btn.clicked.connect(self._on_send_pos)
        pos_layout.addWidget(self.pos_send_btn, 5, 0, 1, 4)

        layout.addWidget(pos_group)

        # ---- 底部快捷按钮 ----
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(4)

        self.zero_btn = QPushButton("位置清零")
        self.zero_btn.setStyleSheet(self._BTN_WARN_STYLE)
        self.zero_btn.clicked.connect(self._on_zero)
        btn_layout.addWidget(self.zero_btn)

        self.stop_btn = QPushButton("立即停止")
        self.stop_btn.setStyleSheet(self._BTN_STOP_STYLE)
        self.stop_btn.clicked.connect(self._on_stop)
        btn_layout.addWidget(self.stop_btn)

        self.unclog_btn = QPushButton("解除堵转")
        self.unclog_btn.setStyleSheet(self._BTN_WARN_STYLE)
        self.unclog_btn.clicked.connect(self._on_unclog)
        btn_layout.addWidget(self.unclog_btn)

        self.sync_btn = QPushButton("触发多机同步运动")
        self.sync_btn.setStyleSheet(self._BTN_SYNC_STYLE)
        self.sync_btn.clicked.connect(self._on_sync)
        btn_layout.addWidget(self.sync_btn)

        layout.addLayout(btn_layout)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    # ========== 事件处理 ==========

    def _on_enable(self):
        """使能 - 由 main.py 注入 addr"""
        pass

    def _on_disable(self):
        """关闭 - 由 main.py 注入 addr"""
        pass

    def _on_send_vel(self):
        """发送速度指令 - 由 main.py 注入 addr"""
        pass

    def _on_send_pos(self):
        """发送位置指令 - 由 main.py 注入 addr"""
        pass

    def _on_zero(self):
        """位置清零"""
        pass

    def _on_stop(self):
        """立即停止"""
        pass

    def _on_unclog(self):
        """解除堵转"""
        pass

    def _on_sync(self):
        """触发多机同步运动 - 由 main.py 注入 addr"""
        pass

    # ========== 命令构建 (供 main.py 调用) ==========

    def build_enable_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.enable(addr, True, False)

    def build_disable_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.enable(addr, False, False)

    def build_vel_cmd(self, addr: int) -> bytes:
        """构建速度模式命令"""
        direction = self.vel_dir_combo.currentData()
        vel = self.vel_speed_spin.value()
        acc = self.vel_acc_spin.value()
        return EmmV5Protocol.vel_control(addr, direction, vel, acc, False)

    def build_pos_cmd(self, addr: int) -> bytes:
        """构建位置模式命令"""
        direction = self.pos_dir_combo.currentData()
        vel = self.pos_speed_spin.value()
        acc = self.pos_acc_spin.value()
        pulses = self.pos_pulses_spin.value()
        raf = self.raf_group.checkedId()
        snf = self.pos_sync_check.isChecked()
        return EmmV5Protocol.pos_control(
            addr, direction, vel, acc, pulses, raf, snf)

    def build_zero_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.reset_curpos_to_zero(addr)

    def build_stop_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.stop_now(addr, False)

    def build_unclog_cmd(self, addr: int) -> bytes:
        return EmmV5Protocol.reset_clog_pro(addr)

    def build_sync_cmd(self, addr: int) -> bytes:
        """构建触发多机同步运动命令
        addr=0: 广播触发所有等待中的电机
        addr=N: 仅触发地址 N 的电机
        """
        return EmmV5Protocol.sync_motion(addr)
