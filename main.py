#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZDT X42S 闭环步进电机上位机 (Emm_V5 固件)
==========================================
基于用户提供的上位机截图与用户手册实现
- 串口通信 / 状态监控 / 驱动参数 / 运动控制 / 回零 / PID 调参 / 修改 ID / 多机同步

启动: python main.py
依赖: PyQt5, pyserial (pip install PyQt5 pyserial)

作者: CodeBuddy
"""

import sys
import os
from datetime import datetime

# 确保能找到项目模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QGridLayout,
    QVBoxLayout, QHBoxLayout, QSplitter, QTextEdit,
    QLabel, QPushButton, QFrame, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QTextCursor

from emm_protocol import EmmV5Protocol, EmmV5Parser, Cmd
from serial_worker import SerialWorker
from widgets.serial_panel import SerialPanel
from widgets.status_panel import StatusPanel
from widgets.driver_param_panel import DriverParamPanel
from widgets.motion_panel import MotionPanel
from widgets.homing_panel import HomingPanel
from widgets.pid_panel import PidPanel
from widgets.id_panel import IdPanel


class ProductImagePlaceholder(QFrame):
    """实物图占位 (右上角)"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Box)
        self.setStyleSheet(
            "QFrame { background-color: #F5F5F5; "
            "border: 1px dashed #CCCCCC; border-radius: 4px; }")
        self.setMinimumSize(200, 150)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        lbl = QLabel("实物图\n(占位)")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            "color: #999999; font-size: 11pt; font-weight: bold;")
        layout.addWidget(lbl)

        hint = QLabel("可替换为电机驱动板照片")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: #CCCCCC; font-size: 8pt;")
        layout.addWidget(hint)


class LogPanel(QFrame):
    """日志面板: 显示 TX/RX HEX 帧 + 时间戳"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Box)
        self.setStyleSheet(
            "QFrame { background-color: #1E1E1E; "
            "border: 1px solid #333333; border-radius: 2px; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        # 标题
        title = QLabel("通信日志 (HEX 帧)")
        title.setStyleSheet(
            "color: #FFFFFF; font-weight: bold; font-size: 9pt;")
        layout.addWidget(title)

        # 日志文本框
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setStyleSheet(
            "QTextEdit { background-color: #1E1E1E; color: #00FF00; "
            "font-family: Consolas; font-size: 9pt; border: none; }")
        self.log_edit.setMaximumHeight(140)
        layout.addWidget(self.log_edit)

    def append(self, level: str, message: str):
        """追加一条日志

        Args:
            level: TX / RX / INFO / ERROR / WARN
            message: 内容
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        # 颜色映射
        color_map = {
            "TX": "#4FC3F7",    # 蓝色
            "RX": "#69F0AE",    # 绿色
            "INFO": "#FFFFFF",  # 白色
            "WARN": "#FFB74D",  # 橙色
            "ERROR": "#FF5252", # 红色
        }
        color = color_map.get(level, "#FFFFFF")

        cursor = self.log_edit.textCursor()
        cursor.movePosition(QTextCursor.End)

        # 时间戳
        fmt_time = QTextCharFormat()
        fmt_time.setForeground(QColor("#888888"))
        cursor.setCharFormat(fmt_time)
        cursor.insertText(f"[{timestamp}] ")

        # 级别
        fmt_level = QTextCharFormat()
        fmt_level.setForeground(QColor(color))
        fmt_level.setFontWeight(QFont.Bold)
        cursor.setCharFormat(fmt_level)
        cursor.insertText(f"{level:5s} ")

        # 消息
        fmt_msg = QTextCharFormat()
        fmt_msg.setForeground(QColor(color))
        cursor.setCharFormat(fmt_msg)
        cursor.insertText(message + "\n")

        # 自动滚动到底部
        self.log_edit.setTextCursor(cursor)
        self.log_edit.ensureCursorVisible()


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.serial_worker = SerialWorker()
        self._init_ui()
        self._connect_signals()

        # 自动刷新状态定时器
        self._auto_refresh_timer = QTimer()
        self._auto_refresh_timer.timeout.connect(self._auto_refresh)
        self._auto_refresh_enabled = False

    def _init_ui(self):
        self.setWindowTitle("ZDT X42S 闭环步进电机上位机 (Emm_V5 固件) v1.0")
        self.setMinimumSize(1280, 860)
        self.resize(1400, 900)

        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)

        # ---- 顶部区域 (3列): 串口 / 原点回零 / 实物图 ----
        top_splitter = QSplitter(Qt.Horizontal)

        self.serial_panel = SerialPanel()
        top_splitter.addWidget(self.serial_panel)

        self.homing_panel = HomingPanel()
        top_splitter.addWidget(self.homing_panel)

        self.product_image = ProductImagePlaceholder()
        top_splitter.addWidget(self.product_image)

        top_splitter.setSizes([300, 600, 250])
        top_splitter.setStretchFactor(0, 0)
        top_splitter.setStretchFactor(1, 1)
        top_splitter.setStretchFactor(2, 0)
        main_layout.addWidget(top_splitter, stretch=0)

        # ---- 中部区域 (4列): 状态 / 驱动参数 / 运动控制 / PID+ID ----
        mid_splitter = QSplitter(Qt.Horizontal)

        self.status_panel = StatusPanel()
        mid_splitter.addWidget(self.status_panel)

        self.driver_param_panel = DriverParamPanel()
        mid_splitter.addWidget(self.driver_param_panel)

        self.motion_panel = MotionPanel()
        mid_splitter.addWidget(self.motion_panel)

        # 右侧: PID + 改ID 垂直堆叠
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)
        self.pid_panel = PidPanel()
        right_layout.addWidget(self.pid_panel)
        self.id_panel = IdPanel()
        right_layout.addWidget(self.id_panel)
        right_layout.addStretch()
        mid_splitter.addWidget(right_widget)

        mid_splitter.setSizes([280, 360, 380, 280])
        mid_splitter.setStretchFactor(0, 1)
        mid_splitter.setStretchFactor(1, 1)
        mid_splitter.setStretchFactor(2, 1)
        mid_splitter.setStretchFactor(3, 1)
        main_layout.addWidget(mid_splitter, stretch=1)

        # ---- 底部日志区 ----
        self.log_panel = LogPanel()
        main_layout.addWidget(self.log_panel)

        # 状态栏
        self.statusBar().showMessage("就绪 - 请选择串口并打开")
        self.statusBar().setStyleSheet(
            "QStatusBar { background-color: #1E3A5F; color: white; }")

        # 全局字体
        font = QFont("Microsoft YaHei UI", 9)
        self.setFont(font)

        # 全局样式
        self.setStyleSheet("""
            QMainWindow { background-color: #FAFAFA; }
            QGroupBox {
                font-weight: bold; color: #1E3A5F;
                border: 1px solid #CCCCCC; border-radius: 4px;
                margin-top: 10px; padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px; padding: 0 5px;
            }
            QLabel { color: #333333; }
            QPushButton:disabled { background-color: #BDBDBD; color: #757575; }
            QSpinBox, QComboBox {
                padding: 2px 4px; border: 1px solid #CCCCCC;
                border-radius: 2px; background-color: white;
            }
        """)

    def _connect_signals(self):
        """连接所有信号槽"""
        # ---- 串口面板 ----
        self.serial_panel.open_requested.connect(self._on_open_serial)
        self.serial_panel.close_requested.connect(self._on_close_serial)

        # ---- 串口工作器 ----
        self.serial_worker.data_received.connect(self._on_data_received)
        self.serial_worker.connection_changed.connect(
            self.serial_panel.set_connected)
        self.serial_worker.connection_changed.connect(
            self._on_connection_changed)
        self.serial_worker.log_requested.connect(self.log_panel.append)
        self.serial_worker.error_occurred.connect(self._on_error)

        # ---- 系统状态面板 ----
        self.status_panel.read_btn.clicked.connect(self._read_system_state)

        # ---- 驱动参数面板 ----
        self.driver_param_panel.read_btn.clicked.connect(
            self._read_driver_param)
        self.driver_param_panel.write_btn.clicked.connect(
            self._write_driver_param)

        # ---- 运动控制面板 ----
        self.motion_panel.enable_btn.clicked.connect(self._enable_motor)
        self.motion_panel.disable_btn.clicked.connect(self._disable_motor)
        self.motion_panel.vel_send_btn.clicked.connect(self._send_vel_cmd)
        self.motion_panel.pos_send_btn.clicked.connect(self._send_pos_cmd)
        self.motion_panel.zero_btn.clicked.connect(self._zero_position)
        self.motion_panel.stop_btn.clicked.connect(self._stop_motor)
        self.motion_panel.unclog_btn.clicked.connect(self._unclog_motor)
        self.motion_panel.sync_btn.clicked.connect(self._trigger_sync)

        # ---- 回零面板 ----
        self.homing_panel.write_btn.clicked.connect(self._write_homing_param)
        self.homing_panel.read_btn.clicked.connect(self._read_homing_param)
        self.homing_panel.set_zero_btn.clicked.connect(self._set_single_zero)
        self.homing_panel.trig_btn.clicked.connect(self._trig_homing)
        self.homing_panel.intrpt_btn.clicked.connect(self._intrpt_homing)

        # ---- PID 面板 ----
        self.pid_panel.read_btn.clicked.connect(self._read_pid)
        self.pid_panel.write_btn.clicked.connect(self._write_pid)

        # ---- ID 面板 ----
        self.id_panel.write_btn.clicked.connect(self._write_id)

    # ========== 电机地址获取 ==========

    @property
    def current_addr(self) -> int:
        """当前选中的电机地址"""
        return self.serial_panel.addr

    # ========== 串口连接 ==========

    def _on_open_serial(self, port_name: str, baudrate: int):
        """打开串口"""
        if self.serial_worker.open(port_name, baudrate):
            self.statusBar().showMessage(
                f"已连接: {port_name} @ {baudrate}bps, 电机地址: "
                f"{self.current_addr}")

    def _on_close_serial(self):
        """关闭串口"""
        self.serial_worker.close()
        self.statusBar().showMessage("已断开")

    def _on_connection_changed(self, connected: bool):
        """连接状态变化"""
        if not connected:
            self.status_panel.clear_all()

    def _on_error(self, msg: str):
        """错误处理"""
        QMessageBox.warning(self, "错误", msg)

    def _send_cmd(self, cmd: bytes):
        """发送命令到串口"""
        if not self.serial_worker.is_open():
            QMessageBox.warning(self, "提示", "请先打开串口")
            return
        self.serial_worker.send(cmd)

    # ========== 系统状态 ==========

    def _read_system_state(self):
        """读取系统状态 (0x43 一次读取所有)"""
        cmd = EmmV5Protocol.read_system_state(self.current_addr)
        self._send_cmd(cmd)

    def _auto_refresh(self):
        """自动刷新状态"""
        if self.serial_worker.is_open():
            self._read_system_state()

    # ========== 驱动参数 ==========

    def _read_driver_param(self):
        """读取驱动参数"""
        cmd = self.driver_param_panel.build_read_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _write_driver_param(self):
        """修改驱动参数 (发送多条命令)"""
        cmds = self.driver_param_panel.build_write_cmds(self.current_addr)
        for cmd in cmds:
            self._send_cmd(cmd)
            QApplication.processEvents()
        self.log_panel.append("INFO",
            f"已发送 {len(cmds)} 条驱动参数修改命令")

    # ========== 运动控制 ==========

    def _enable_motor(self):
        cmd = self.motion_panel.build_enable_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _disable_motor(self):
        cmd = self.motion_panel.build_disable_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _send_vel_cmd(self):
        cmd = self.motion_panel.build_vel_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _send_pos_cmd(self):
        """发送位置指令"""
        cmd = self.motion_panel.build_pos_cmd(self.current_addr)
        snf = self.motion_panel.pos_sync_check.isChecked()
        self._send_cmd(cmd)
        if snf:
            self.log_panel.append("INFO",
                f"电机[{self.current_addr}]已收到同步等待指令 (snF=1, 缓存中)")
            self.log_panel.append("INFO",
                "继续给其他电机发指令, 全部发完后将地址选为0, "
                "再点[触发多机同步运动]")

    def _zero_position(self):
        cmd = self.motion_panel.build_zero_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _stop_motor(self):
        cmd = self.motion_panel.build_stop_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _unclog_motor(self):
        cmd = self.motion_panel.build_unclog_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _trigger_sync(self):
        """触发多机同步运动
        使用当前电机地址:
          - 地址=0: 广播触发所有等待中的电机 (标准用法)
          - 地址=N: 仅触发地址N的电机
        """
        addr = self.current_addr
        if addr != 0:
            self.log_panel.append("WARN",
                f"当前地址为 {addr}, 将仅触发该地址电机。"
                f"若要触发所有电机, 请将地址选为 0 后再点击")
        cmd = self.motion_panel.build_sync_cmd(addr)
        self._send_cmd(cmd)
        if addr == 0:
            self.log_panel.append("INFO",
                "已广播触发多机同步运动 (00 FF 66 6B), "
                "所有等待中的电机同时启动")
        else:
            self.log_panel.append("INFO",
                f"已触发地址[{addr}]的同步运动 ({addr:02X} FF 66 6B)")

    # ========== 回零 ==========

    def _write_homing_param(self):
        cmd = self.homing_panel.build_write_homing_param_cmd(
            self.current_addr)
        self._send_cmd(cmd)

    def _read_homing_param(self):
        # Emm_V5 没有专门的读取回零参数命令, 通过读驱动配置获取
        cmd = EmmV5Protocol.read_conf(self.current_addr)
        self._send_cmd(cmd)

    def _set_single_zero(self):
        cmd = self.homing_panel.build_set_zero_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _trig_homing(self):
        cmd = self.homing_panel.build_trig_homing_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _intrpt_homing(self):
        cmd = self.homing_panel.build_intrpt_cmd(self.current_addr)
        self._send_cmd(cmd)

    # ========== PID ==========

    def _read_pid(self):
        cmd = self.pid_panel.build_read_cmd(self.current_addr)
        self._send_cmd(cmd)

    def _write_pid(self):
        cmd = self.pid_panel.build_write_cmd(self.current_addr)
        self._send_cmd(cmd)

    # ========== 修改 ID ==========

    def _write_id(self):
        """修改驱动 ID"""
        reply = QMessageBox.question(
            self, "确认修改 ID",
            f"确定要将当前电机 (地址 {self.current_addr}) 的 ID "
            f"修改为 {self.id_panel.id_spin.value()} 吗?\n"
            "修改后需要重新打开串口, 使用新地址通信。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No)
        if reply == QMessageBox.Yes:
            cmd = self.id_panel.build_cmd(self.current_addr)
            self._send_cmd(cmd)

    # ========== 响应数据分发 ==========

    def _on_data_received(self, data: bytes):
        """处理接收到的数据帧, 根据功能码分发"""
        if len(data) < 3:
            return

        # 响应帧第 2 字节是功能码 (第 1 字节是地址)
        func_code = data[1]

        try:
            if func_code == Cmd.READ_SYS_STATE:
                # 系统状态 (0x43)
                state = EmmV5Parser.parse_system_state(data)
                if state:
                    self.status_panel.update_state(state)

            elif func_code == Cmd.READ_FLAG:
                # 状态标志 (0x3A)
                flags = EmmV5Parser.parse_flag(data)
                self.status_panel.update_flags(flags)

            elif func_code == Cmd.READ_OFLAG:
                # 回零状态 (0x3B)
                oflags = EmmV5Parser.parse_oflag(data)
                self.status_panel.update_flags(oflags)

            elif func_code == Cmd.READ_CPOS:
                # 实时位置 (0x36)
                angle, direction = EmmV5Parser.parse_position(data)
                self.status_panel.update_cpos(angle)

            elif func_code == Cmd.READ_VEL:
                # 实时转速 (0x35)
                vel = EmmV5Parser.parse_speed(data)
                self.status_panel.update_vel(vel)

            elif func_code == Cmd.READ_VBUS:
                # 总线电压 (0x24)
                vbus = EmmV5Parser.parse_vbus(data)
                self.status_panel.update_vbus(vbus)

            elif func_code == Cmd.READ_CPHA:
                # 相电流 (0x27)
                cpha = EmmV5Parser.parse_cpha(data)
                self.status_panel.update_cpha(cpha)

            elif func_code == Cmd.READ_ENCL:
                # 编码器值 (0x31)
                encl = EmmV5Parser.parse_encl(data)
                self.status_panel.update_encl(encl)

            elif func_code == Cmd.READ_TPOS:
                # 目标位置 (0x33)
                tpos = EmmV5Parser.parse_tpos(data)
                self.status_panel.update_tpos(tpos)

            elif func_code == Cmd.READ_PERR:
                # 位置误差 (0x37)
                perr = EmmV5Parser.parse_perr(data)
                self.status_panel.update_perr(perr)

            elif func_code == Cmd.READ_PID:
                # PID 参数 (0x21)
                pid = EmmV5Parser.parse_pid(data)
                self.pid_panel.update_from_response(pid)

            elif func_code == Cmd.READ_VER:
                # 固件版本 (0x1F)
                ver = EmmV5Parser.parse_version(data)
                if ver:
                    self.log_panel.append("INFO",
                        f"固件版本: V{ver.get('fw_main', 0)}."
                        f"{ver.get('fw_sub', 0)}, "
                        f"硬件: V{ver.get('hw_main', 0)}."
                        f"{ver.get('hw_sub', 0)}")

            # 其他命令的回复 (如 0xF3/0xFD/0x4C 等的 ACK) 不需要特殊处理
        except Exception as e:
            self.log_panel.append("WARN", f"解析响应失败: {e}")

    # ========== 窗口关闭 ==========

    def closeEvent(self, event):
        """关闭窗口时清理资源"""
        if self.serial_worker.is_open():
            self.serial_worker.close()
        event.accept()


def main():
    """程序入口"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # 高 DPI 支持
    try:
        from PyQt5.QtCore import QT_VERSION_STR
        if QT_VERSION_STR >= '5.6':
            QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
            QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    except Exception:
        pass

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
