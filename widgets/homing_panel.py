#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
原点回零面板
============
按截图布局实现两个子区域:
  1. 回零参数区: 模式(Nearest/Dir/Senless/EndStop)/方向/速度/超时/
                无限位检测(转速/电流/时间)/上电自动触发/是否存储
                + 读取/修改按钮
  2. 命令触发区: 触发回零/设置单圈零点/强制中断退出

信号:
  - send_requested(bytes): 请求发送命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QCheckBox, QHBoxLayout, QVBoxLayout
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

from emm_protocol import EmmV5Protocol


class HomingPanel(QGroupBox):
    """原点回零面板"""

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
    _BTN_TRIG_STYLE = """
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

    def __init__(self, parent=None):
        super().__init__("原点回零", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setSpacing(8)

        # ---- 回零参数区 ----
        param_group = QGroupBox("回零参数")
        param_layout = QGridLayout(param_group)
        param_layout.setHorizontalSpacing(6)
        param_layout.setVerticalSpacing(4)

        row = 0
        # 回零模式
        param_layout.addWidget(QLabel("回零模式:"), row, 0)
        self.o_mode_combo = QComboBox()
        self.o_mode_combo.addItem("Nearest (单圈就近)", 0)
        self.o_mode_combo.addItem("Dir (单圈指定方向)", 1)
        self.o_mode_combo.addItem("Senless (无限位碰撞)", 2)
        self.o_mode_combo.addItem("EndStop (限位开关)", 3)
        param_layout.addWidget(self.o_mode_combo, row, 1, 1, 3)
        row += 1

        # 回零方向
        param_layout.addWidget(QLabel("回零方向:"), row, 0)
        self.o_dir_combo = QComboBox()
        self.o_dir_combo.addItem("CW (顺时针)", 0)
        self.o_dir_combo.addItem("CCW (逆时针)", 1)
        param_layout.addWidget(self.o_dir_combo, row, 1)

        # 回零速度
        param_layout.addWidget(QLabel("回零速度:"), row, 2)
        self.o_vel_spin = QSpinBox()
        self.o_vel_spin.setRange(0, 3000)
        self.o_vel_spin.setValue(100)
        self.o_vel_spin.setSuffix(" RPM")
        param_layout.addWidget(self.o_vel_spin, row, 3)
        row += 1

        # 回零超时
        param_layout.addWidget(QLabel("超时时间:"), row, 0)
        self.o_tmo_spin = QSpinBox()
        self.o_tmo_spin.setRange(0, 60000)
        self.o_tmo_spin.setValue(5000)
        self.o_tmo_spin.setSuffix(" ms")
        param_layout.addWidget(self.o_tmo_spin, row, 1)

        # 上电自动触发回零
        self.potf_check = QCheckBox("上电自动触发回零")
        param_layout.addWidget(self.potf_check, row, 2, 1, 2)
        row += 1

        # ---- 无限位碰撞参数 ----
        sep = QLabel("── 无限位碰撞回零参数 ──")
        sep.setStyleSheet("color: #999999; font-size: 8pt;")
        param_layout.addWidget(sep, row, 0, 1, 4)
        row += 1

        param_layout.addWidget(QLabel("检测转速:"), row, 0)
        self.sl_vel_spin = QSpinBox()
        self.sl_vel_spin.setRange(0, 3000)
        self.sl_vel_spin.setValue(30)
        self.sl_vel_spin.setSuffix(" RPM")
        param_layout.addWidget(self.sl_vel_spin, row, 1)

        param_layout.addWidget(QLabel("检测电流:"), row, 2)
        self.sl_ma_spin = QSpinBox()
        self.sl_ma_spin.setRange(0, 6000)
        self.sl_ma_spin.setValue(1500)
        self.sl_ma_spin.setSuffix(" mA")
        param_layout.addWidget(self.sl_ma_spin, row, 3)
        row += 1

        param_layout.addWidget(QLabel("检测时间:"), row, 0)
        self.sl_ms_spin = QSpinBox()
        self.sl_ms_spin.setRange(0, 65535)
        self.sl_ms_spin.setValue(500)
        self.sl_ms_spin.setSuffix(" ms")
        param_layout.addWidget(self.sl_ms_spin, row, 1)
        row += 1

        # 是否存储
        self.save_check = QCheckBox("存储到 Flash (掉电不丢失)")
        self.save_check.setChecked(True)
        param_layout.addWidget(self.save_check, row, 0, 1, 4)
        row += 1

        # 读取/修改按钮
        btn_layout = QHBoxLayout()
        self.read_btn = QPushButton("读取回零参数")
        self.read_btn.setStyleSheet(self._BTN_READ_STYLE)
        btn_layout.addWidget(self.read_btn)

        self.write_btn = QPushButton("修改回零参数")
        self.write_btn.setStyleSheet(self._BTN_WRITE_STYLE)
        self.write_btn.clicked.connect(self._on_write_params)
        btn_layout.addWidget(self.write_btn)
        param_layout.addLayout(btn_layout, row, 0, 1, 4)

        layout.addWidget(param_group)

        # ---- 命令触发区 ----
        trig_group = QGroupBox("命令触发回零")
        trig_layout = QGridLayout(trig_group)
        trig_layout.setHorizontalSpacing(6)
        trig_layout.setVerticalSpacing(4)

        # 触发回零的模式 (可与上面参数不同)
        trig_layout.addWidget(QLabel("回零模式:"), 0, 0)
        self.trig_mode_combo = QComboBox()
        self.trig_mode_combo.addItem("Nearest (单圈就近)", 0)
        self.trig_mode_combo.addItem("Dir (单圈指定方向)", 1)
        self.trig_mode_combo.addItem("Senless (无限位碰撞)", 2)
        self.trig_mode_combo.addItem("EndStop (限位开关)", 3)
        trig_layout.addWidget(self.trig_mode_combo, 0, 1)

        # 多机同步
        self.trig_sync_check = QCheckBox("多机同步标志")
        trig_layout.addWidget(self.trig_sync_check, 0, 2)

        # 操作按钮
        op_layout = QHBoxLayout()
        self.set_zero_btn = QPushButton("设置单圈零点")
        self.set_zero_btn.setStyleSheet(self._BTN_WRITE_STYLE)
        op_layout.addWidget(self.set_zero_btn)

        self.trig_btn = QPushButton("触发回零")
        self.trig_btn.setStyleSheet(self._BTN_TRIG_STYLE)
        op_layout.addWidget(self.trig_btn)

        self.intrpt_btn = QPushButton("强制中断")
        self.intrpt_btn.setStyleSheet(self._BTN_STOP_STYLE)
        op_layout.addWidget(self.intrpt_btn)

        trig_layout.addLayout(op_layout, 1, 0, 1, 3)

        layout.addWidget(trig_group)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _on_write_params(self):
        """修改回零参数 - 由 main.py 注入 addr"""
        pass

    # ========== 命令构建 (供 main.py 调用) ==========

    def build_write_homing_param_cmd(self, addr: int) -> bytes:
        """构建修改回零参数命令 (0x4C, 20字节)"""
        svf = self.save_check.isChecked()
        o_mode = self.o_mode_combo.currentData()
        o_dir = self.o_dir_combo.currentData()
        o_vel = self.o_vel_spin.value()
        o_tmo = self.o_tmo_spin.value()
        sl_vel = self.sl_vel_spin.value()
        sl_ma = self.sl_ma_spin.value()
        sl_ms = self.sl_ms_spin.value()
        potf = self.potf_check.isChecked()
        return EmmV5Protocol.set_homing_param(
            addr, svf, o_mode, o_dir, o_vel, o_tmo,
            sl_vel, sl_ma, sl_ms, potf)

    def build_set_zero_cmd(self, addr: int) -> bytes:
        """构建设置单圈零点命令 (0x93)"""
        svf = self.save_check.isChecked()
        return EmmV5Protocol.set_single_zero(addr, svf)

    def build_trig_homing_cmd(self, addr: int) -> bytes:
        """构建触发回零命令 (0x9A)"""
        o_mode = self.trig_mode_combo.currentData()
        snf = self.trig_sync_check.isChecked()
        return EmmV5Protocol.trig_homing(addr, o_mode, snf)

    def build_intrpt_cmd(self, addr: int) -> bytes:
        """构建强制中断回零命令 (0x9C)"""
        return EmmV5Protocol.intrpt_homing(addr)
