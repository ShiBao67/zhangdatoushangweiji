#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
驱动参数面板
============
按截图布局实现:
  - 电机类型 (0.9°/1.8°)
  - 控制模式 (开环/闭环 FOC)
  - 细分数
  - En 脚有效电平 (Hold/L/High)
  - Dir 脚正方向 (CW/CCW)
  - 闭环最大电流 / 开环工作电流
  - 堵转保护 (检测转速/电流/时间 + Enable)
  - 位置到达窗口
  - 掉电记录
  - 读取/修改按钮

信号:
  - send_requested(bytes): 请求发送命令
  - log_requested(str): 日志
"""

from PyQt5.QtWidgets import (
    QGroupBox, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QCheckBox, QHBoxLayout
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

from emm_protocol import EmmV5Protocol


class DriverParamPanel(QGroupBox):
    """驱动参数面板"""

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
        super().__init__("修改驱动参数", parent)
        self._init_ui()

    def _init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(10, 18, 10, 10)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(6)

        row = 0

        # ---- 电机类型 ----
        layout.addWidget(QLabel("电机类型:"), row, 0)
        self.motor_type_combo = QComboBox()
        self.motor_type_combo.addItem("1.8° (200步/圈)", 0)
        self.motor_type_combo.addItem("0.9° (400步/圈)", 1)
        layout.addWidget(self.motor_type_combo, row, 1)

        # ---- 控制模式 ----
        layout.addWidget(QLabel("控制模式:"), row, 2)
        self.ctrl_mode_combo = QComboBox()
        self.ctrl_mode_combo.addItem("闭环 FOC", 1)
        self.ctrl_mode_combo.addItem("开环模式", 0)
        layout.addWidget(self.ctrl_mode_combo, row, 3)
        row += 1

        # ---- 细分数 ----
        layout.addWidget(QLabel("细  分:"), row, 0)
        self.mstep_combo = QComboBox()
        for v in [1, 2, 4, 8, 16, 32, 64, 128, 256]:
            self.mstep_combo.addItem(str(v), v)
        self.mstep_combo.setCurrentText("16")
        layout.addWidget(self.mstep_combo, row, 1)

        # ---- Dir 方向 ----
        layout.addWidget(QLabel("Dir方向:"), row, 2)
        self.dir_combo = QComboBox()
        self.dir_combo.addItem("CW (顺时针)", 0)
        self.dir_combo.addItem("CCW (逆时针)", 1)
        layout.addWidget(self.dir_combo, row, 3)
        row += 1

        # ---- En 电平 ----
        layout.addWidget(QLabel("En电平:"), row, 0)
        self.en_level_combo = QComboBox()
        self.en_level_combo.addItem("Hold (保持)")
        self.en_level_combo.addItem("L (低电平有效)")
        self.en_level_combo.addItem("High (高电平有效)")
        layout.addWidget(self.en_level_combo, row, 1)

        # ---- 闭环最大电流 ----
        layout.addWidget(QLabel("闭环电流:"), row, 2)
        self.foc_ma_spin = QSpinBox()
        self.foc_ma_spin.setRange(0, 6000)
        self.foc_ma_spin.setValue(1500)
        self.foc_ma_spin.setSuffix(" mA")
        layout.addWidget(self.foc_ma_spin, row, 3)
        row += 1

        # ---- 开环工作电流 ----
        layout.addWidget(QLabel("开环电流:"), row, 0)
        self.om_ma_spin = QSpinBox()
        self.om_ma_spin.setRange(0, 6000)
        self.om_ma_spin.setValue(1500)
        self.om_ma_spin.setSuffix(" mA")
        layout.addWidget(self.om_ma_spin, row, 1)

        # ---- 位置到达窗口 ----
        layout.addWidget(QLabel("到达窗口:"), row, 2)
        self.pos_window_spin = QSpinBox()
        self.pos_window_spin.setRange(1, 65535)
        self.pos_window_spin.setValue(8)  # 0.8°
        self.pos_window_spin.setSuffix(" (0.1°)")
        layout.addWidget(self.pos_window_spin, row, 3)
        row += 1

        # ---- 堵转保护参数 ----
        layout.addWidget(QLabel("堵转保护:"), row, 0)
        stall_layout = QHBoxLayout()
        stall_layout.setSpacing(4)
        self.stall_enable = QCheckBox("使能")
        self.stall_enable.setChecked(True)
        stall_layout.addWidget(self.stall_enable)

        stall_layout.addWidget(QLabel("转速:"))
        self.stall_vel = QSpinBox()
        self.stall_vel.setRange(0, 3000)
        self.stall_vel.setValue(100)
        self.stall_vel.setSuffix(" RPM")
        self.stall_vel.setFixedWidth(80)
        stall_layout.addWidget(self.stall_vel)

        stall_layout.addWidget(QLabel("电流:"))
        self.stall_ma = QSpinBox()
        self.stall_ma.setRange(0, 6000)
        self.stall_ma.setValue(1500)
        self.stall_ma.setSuffix(" mA")
        self.stall_ma.setFixedWidth(80)
        stall_layout.addWidget(self.stall_ma)
        layout.addLayout(stall_layout, row, 1, 1, 3)
        row += 1

        # 堵转检测时间
        layout.addWidget(QLabel("检测时间:"), row, 0)
        self.stall_ms = QSpinBox()
        self.stall_ms.setRange(0, 65535)
        self.stall_ms.setValue(1000)
        self.stall_ms.setSuffix(" ms")
        layout.addWidget(self.stall_ms, row, 1)
        row += 1

        # ---- 掉电记录 ----
        self.pd_flag_check = QCheckBox("掉电记录 (断电后保留参数)")
        self.pd_flag_check.setChecked(True)
        layout.addWidget(self.pd_flag_check, row, 0, 1, 2)
        row += 1

        # ---- 是否存储 ----
        self.save_check = QCheckBox("存储到 Flash (掉电不丢失)")
        self.save_check.setChecked(True)
        layout.addWidget(self.save_check, row, 0, 1, 2)
        row += 1

        # ---- 按钮行 ----
        btn_layout = QHBoxLayout()
        self.read_btn = QPushButton("读取驱动参数")
        self.read_btn.setStyleSheet(self._BTN_READ_STYLE)
        self.read_btn.clicked.connect(self._on_read_clicked)
        btn_layout.addWidget(self.read_btn)

        self.write_btn = QPushButton("修改驱动参数")
        self.write_btn.setStyleSheet(self._BTN_WRITE_STYLE)
        self.write_btn.clicked.connect(self._on_write_clicked)
        btn_layout.addWidget(self.write_btn)
        layout.addLayout(btn_layout, row, 0, 1, 4)

        # 字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

    def _on_read_clicked(self):
        """读取按钮: 由 main.py 注入 addr 后发送"""
        pass

    def _on_write_clicked(self):
        """修改按钮: 由 main.py 注入 addr 后逐项发送"""
        pass

    # ========== 命令构建 (供 main.py 调用) ==========

    def build_read_cmd(self, addr: int) -> bytes:
        """构建读取驱动参数命令"""
        return EmmV5Protocol.read_conf(addr)

    def build_write_cmds(self, addr: int) -> list:
        """构建修改驱动参数命令列表 (多个命令)

        Returns:
            list of bytes: 多条命令
        """
        cmds = []
        svf = self.save_check.isChecked()

        # 控制模式
        mode = self.ctrl_mode_combo.currentData()
        cmds.append(EmmV5Protocol.modify_ctrl_mode(addr, svf, mode))

        # 细分
        mstep = self.mstep_combo.currentData()
        cmds.append(EmmV5Protocol.modify_microstep(addr, svf, mstep))

        # 方向
        direction = self.dir_combo.currentData()
        cmds.append(EmmV5Protocol.modify_dir(addr, svf, direction))

        # 闭环电流
        foc_ma = self.foc_ma_spin.value()
        cmds.append(EmmV5Protocol.modify_foc_ma(addr, svf, foc_ma))

        # 开环电流
        om_ma = self.om_ma_spin.value()
        cmds.append(EmmV5Protocol.modify_om_ma(addr, svf, om_ma))

        # 位置到达窗口
        prw = self.pos_window_spin.value()
        cmds.append(EmmV5Protocol.modify_pos_window(addr, svf, prw))

        # 掉电记录
        pd_flag = self.pd_flag_check.isChecked()
        cmds.append(EmmV5Protocol.modify_pd_flag(addr, pd_flag))

        return cmds

    # ========== 参数回填 (从读取响应更新 UI) ==========

    def update_from_conf(self, conf: dict):
        """从驱动配置响应更新 UI (待协议完善后实现)"""
        # TODO: 解析 0x42 响应并回填
        pass
