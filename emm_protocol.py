#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZDT X42S 闭环步进电机 Emm_V5 固件通信协议层
================================================
基于张大头 ZDT_X42S 系列 Emm_V5 固件协议实现
帧格式: [addr][func_code][data...][0x6B]

参考实现:
  - 12.例程_树莓派Python/树莓派Python_串口通讯控制.py
  - 10.例程_STM32F103/HAL库/Emm固件模式/串口通讯/.../BSP/Emm_V5.c
  - 3.说明书/ZDT_X42S第二代闭环步进电机用户手册V1.0.5

作者: CodeBuddy
"""

import struct
from enum import IntEnum


# ==================== 协议常量 ====================
CHECKSUM = 0x6B  # 固定校验字节


# ==================== 功能码定义 ====================
class Cmd:
    """Emm_V5 功能码"""
    # ---- 触发动作类 ----
    RESET_CURPOS_ZERO = 0x0A  # 将当前位置清零 (辅助码 0x6D)
    RESET_CLOG_PRO = 0x0E     # 解除堵转保护 (辅助码 0x52)
    RESTORE_FACTORY = 0x0F    # 恢复出厂设置 (辅助码 0x5F)

    # ---- 读取参数类 ----
    READ_VER = 0x1F           # 读取固件版本和硬件版本
    READ_RL = 0x20            # 读取相电阻和相电感
    READ_PID = 0x21           # 读取 PID 参数
    READ_INTEG_LIMIT = 0x23   # 读取积分限幅/刚性系数
    READ_VBUS = 0x24          # 读取总线电压
    READ_CBUS = 0x26          # 读取总线电流
    READ_CPHA = 0x27          # 读取相电流
    READ_ENCL = 0x31          # 读取经过线性化校准后的编码器值
    READ_TPOS = 0x33          # 读取电机目标位置角度
    READ_VEL = 0x35           # 读取电机实时转速
    READ_CPOS = 0x36          # 读取电机实时位置角度
    READ_PERR = 0x37          # 读取电机位置误差角度
    READ_TEMP = 0x39          # 读取电机实时温度
    READ_FLAG = 0x3A          # 读取使能/到位/堵转状态标志位
    READ_OFLAG = 0x3B         # 读取正在回零/回零失败状态标志位
    READ_CONF = 0x42          # 读取驱动参数 (辅助码 0x6C)
    READ_SYS_STATE = 0x43     # 读取系统状态参数 (辅助码 0x7A)

    # ---- 修改驱动参数类 ----
    MODIFY_ID = 0xAE          # 修改电机 ID 地址 (辅助码 0x4B)
    MODIFY_MICROSTEP = 0x84   # 修改细分 (辅助码 0x8A)
    MODIFY_PD_FLAG = 0x50     # 修改掉电标志
    MODIFY_CTRL_MODE = 0x46   # 修改开环/闭环控制模式 (辅助码 0x69)
    MODIFY_DIR = 0xD4         # 修改电机运动正方向 (辅助码 0x60)
    MODIFY_FOC_MA = 0x45      # 修改闭环模式最大电流 (辅助码 0x66)
    MODIFY_OM_MA = 0x44       # 修改开环模式工作电流 (辅助码 0x33)
    MODIFY_POS_WINDOW = 0xD1  # 修改位置到达窗口 (辅助码 0x07)
    WRITE_PID = 0x4A          # 修改 PID 参数 (辅助码 0xC3)

    # ---- 回零类 ----
    SET_HOMING_PARAM = 0x4C   # 设置回零参数 (辅助码 0xAE)
    SET_SINGLE_ZERO = 0x93    # 设置单圈回零的零点位置 (辅助码 0x88)
    TRIG_HOMING = 0x9A        # 触发回零
    INTRPT_HOMING = 0x9C      # 强制中断退出回零 (辅助码 0x48)

    # ---- 运动控制类 ----
    ENABLE = 0xF3             # 使能信号控制 (辅助码 0xAB)
    VEL_MODE = 0xF6           # 速度模式
    POS_MODE = 0xFD           # 位置模式
    STOP_NOW = 0xFE           # 立即停止 (辅助码 0x98)
    SYNC_MOTION = 0xFF        # 触发多机同步运动 (辅助码 0x66)


# ==================== 系统参数枚举 ====================
class SysParam(IntEnum):
    """读取系统参数时使用的辅助码"""
    S_VER = 0      # 固件版本
    S_RL = 1       # 相电阻相电感
    S_PID = 2      # PID 参数
    S_VBUS = 3     # 总线电压
    S_CPHA = 5     # 相电流
    S_ENCL = 7     # 编码器线性化值
    S_TPOS = 8     # 目标位置
    S_VEL = 9      # 实时转速
    S_CPOS = 10    # 实时位置
    S_PERR = 11    # 位置误差
    S_FLAG = 13    # 状态标志
    S_Conf = 14    # 驱动参数
    S_State = 15   # 系统状态
    S_ORG = 16     # 回零状态


# ==================== 工具函数 ====================
def _u8(v: int) -> int:
    """限制为 0-255"""
    return v & 0xFF


def _u16_be(v: int) -> bytes:
    """16位无符号大端编码"""
    return bytes([_u8(v >> 8), _u8(v)])


def _u32_be(v: int) -> bytes:
    """32位无符号大端编码"""
    return bytes([_u8(v >> 24), _u8(v >> 16), _u8(v >> 8), _u8(v)])


def _pack(cmd_list: list) -> bytes:
    """打包命令帧，自动追加 0x6B 校验字节"""
    return bytes(cmd_list) + bytes([CHECKSUM])


def _bool_byte(b: bool) -> int:
    """布尔转字节"""
    return 0x01 if b else 0x00


# ==================== Emm_V5 协议层 ====================
class EmmV5Protocol:
    """Emm_V5 固件协议封装"""

    # ========== 触发动作类 ==========

    @staticmethod
    def reset_curpos_to_zero(addr: int) -> bytes:
        """将当前位置清零 (0x0A)"""
        return _pack([addr, Cmd.RESET_CURPOS_ZERO, 0x6D])

    @staticmethod
    def reset_clog_pro(addr: int) -> bytes:
        """解除堵转保护 (0x0E)"""
        return _pack([addr, Cmd.RESET_CLOG_PRO, 0x52])

    @staticmethod
    def restore_factory(addr: int) -> bytes:
        """恢复出厂设置 (0x0F)"""
        return _pack([addr, Cmd.RESTORE_FACTORY, 0x5F])

    # ========== 运动控制类 ==========

    @staticmethod
    def enable(addr: int, state: bool, snf: bool = False) -> bytes:
        """使能/关闭电机 (0xF3)

        Args:
            addr: 电机地址 (1-255, 0 为广播)
            state: True=使能, False=关闭
            snf: 多机同步标志
        """
        return _pack([
            addr, Cmd.ENABLE, 0xAB,
            _bool_byte(state), _bool_byte(snf)
        ])

    @staticmethod
    def vel_control(addr: int, direction: int, vel_rpm: int,
                    acc: int = 0, snf: bool = False) -> bytes:
        """速度模式控制 (0xF6)

        Args:
            addr: 电机地址
            direction: 0=CW, 1=CCW
            vel_rpm: 速度 RPM (0-3000)
            acc: 加速度 RPM/s (0-255, 0=直接启动)
            snf: 多机同步标志
        """
        return _pack([
            addr, Cmd.VEL_MODE, _u8(direction),
            *_u16_be(vel_rpm), _u8(acc), _bool_byte(snf)
        ])

    @staticmethod
    def pos_control(addr: int, direction: int, vel_rpm: int, acc: int,
                    pulses: int, raf: int = 0, snf: bool = False) -> bytes:
        """位置模式控制 (0xFD)

        Args:
            addr: 电机地址
            direction: 0=CW, 1=CCW
            vel_rpm: 速度 RPM (0-3000)
            acc: 加速度 (0-255, 0=直接启动)
            pulses: 脉冲数 (int32, 可为负)
            raf: 相位/绝对运动标志
                 0=相对上一次输入目标位置
                 1=绝对位置
                 2=相对当前实时位置 (最常用)
            snf: 多机同步标志
        """
        # 处理负数脉冲
        if pulses < 0:
            pulses = pulses & 0xFFFFFFFF
        return _pack([
            addr, Cmd.POS_MODE, _u8(direction),
            *_u16_be(vel_rpm), _u8(acc),
            *_u32_be(pulses), _u8(raf), _bool_byte(snf)
        ])

    @staticmethod
    def stop_now(addr: int, snf: bool = False) -> bytes:
        """立即停止 (0xFE) - 不经过减速"""
        return _pack([addr, Cmd.STOP_NOW, 0x98, _bool_byte(snf)])

    @staticmethod
    def sync_motion(addr: int = 0) -> bytes:
        """触发多机同步运动 (0xFF)
        addr=0 (默认): 广播, 触发所有等待中的电机同时启动
        addr=N: 仅触发地址 N 的电机 (单机时无同步意义)
        同步运动标准流程:
          1. 勾选"多机同步标志" (snF=1)
          2. 选电机1 → 发送位置/速度指令 (电机1缓存等待)
          3. 选电机2 → 发送位置/速度指令 (电机2缓存等待)
          4. ... (对所有需要同步的电机重复)
          5. 将电机地址选择为 0 (广播)
          6. 点击"触发多机同步运动" → 发送 00 FF 66 6B
        """
        return _pack([_u8(addr), Cmd.SYNC_MOTION, 0x66])

    # ========== 读取参数类 ==========

    @staticmethod
    def read_param(addr: int, param: SysParam) -> bytes:
        """读取单个系统参数"""
        return _pack([addr, _u8(param)])

    @staticmethod
    def read_version(addr: int) -> bytes:
        """读取固件版本和硬件版本"""
        return _pack([addr, Cmd.READ_VER])

    @staticmethod
    def read_vbus(addr: int) -> bytes:
        """读取总线电压"""
        return _pack([addr, Cmd.READ_VBUS])

    @staticmethod
    def read_cpha(addr: int) -> bytes:
        """读取相电流"""
        return _pack([addr, Cmd.READ_CPHA])

    @staticmethod
    def read_encl(addr: int) -> bytes:
        """读取经过线性化校准后的编码器值"""
        return _pack([addr, Cmd.READ_ENCL])

    @staticmethod
    def read_tpos(addr: int) -> bytes:
        """读取电机目标位置角度"""
        return _pack([addr, Cmd.READ_TPOS])

    @staticmethod
    def read_vel(addr: int) -> bytes:
        """读取电机实时转速"""
        return _pack([addr, Cmd.READ_VEL])

    @staticmethod
    def read_cpos(addr: int) -> bytes:
        """读取电机实时位置角度"""
        return _pack([addr, Cmd.READ_CPOS])

    @staticmethod
    def read_perr(addr: int) -> bytes:
        """读取电机位置误差角度"""
        return _pack([addr, Cmd.READ_PERR])

    @staticmethod
    def read_flag(addr: int) -> bytes:
        """读取使能/到位/堵转状态标志位 (0x3A)"""
        return _pack([addr, Cmd.READ_FLAG])

    @staticmethod
    def read_oflag(addr: int) -> bytes:
        """读取正在回零/回零失败状态标志位 (0x3B)"""
        return _pack([addr, Cmd.READ_OFLAG])

    @staticmethod
    def read_system_state(addr: int) -> bytes:
        """读取系统状态参数 (0x43) - 一次读取所有状态"""
        return _pack([addr, Cmd.READ_SYS_STATE, 0x7A])

    @staticmethod
    def read_conf(addr: int) -> bytes:
        """读取驱动配置参数 (0x42)"""
        return _pack([addr, Cmd.READ_CONF, 0x6C])

    @staticmethod
    def read_pid(addr: int) -> bytes:
        """读取 PID 参数 (0x21)"""
        return _pack([addr, Cmd.READ_PID])

    @staticmethod
    def read_pos_window(addr: int) -> bytes:
        """读取位置到达窗口 (0x41)"""
        return _pack([addr, 0x41])

    # ========== 修改驱动参数类 ==========

    @staticmethod
    def modify_id(addr: int, svf: bool, new_id: int) -> bytes:
        """修改电机 ID 地址 (0xAE)

        Args:
            addr: 当前电机地址
            svf: 是否存储到 Flash
            new_id: 新地址 (1-255, 0 为广播)
        """
        return _pack([
            addr, Cmd.MODIFY_ID, 0x4B,
            _bool_byte(svf), _u8(new_id)
        ])

    @staticmethod
    def modify_microstep(addr: int, svf: bool, mstep: int) -> bytes:
        """修改细分值 (0x84)

        Args:
            mstep: 细分数 (1-255, 0=256 细分, 默认 16)
        """
        return _pack([
            addr, Cmd.MODIFY_MICROSTEP, 0x8A,
            _bool_byte(svf), _u8(mstep)
        ])

    @staticmethod
    def modify_pd_flag(addr: int, pdf: bool) -> bytes:
        """修改掉电记录标志 (0x50)"""
        return _pack([addr, Cmd.MODIFY_PD_FLAG, _bool_byte(pdf)])

    @staticmethod
    def modify_ctrl_mode(addr: int, svf: bool, mode: int) -> bytes:
        """修改控制模式 (0x46)

        Args:
            mode: 0=开环模式, 1=闭环 FOC 模式
        """
        return _pack([
            addr, Cmd.MODIFY_CTRL_MODE, 0x69,
            _bool_byte(svf), _u8(mode)
        ])

    @staticmethod
    def modify_dir(addr: int, svf: bool, direction: int) -> bytes:
        """修改电机运动正方向 (0xD4)

        Args:
            direction: 0=CW (顺时针), 1=CCW (逆时针)
        """
        return _pack([
            addr, Cmd.MODIFY_DIR, 0x60,
            _bool_byte(svf), _u8(direction)
        ])

    @staticmethod
    def modify_foc_ma(addr: int, svf: bool, current_ma: int) -> bytes:
        """修改闭环模式最大电流 (0x45)

        Args:
            current_ma: 电流 mA (0-6000)
        """
        return _pack([
            addr, Cmd.MODIFY_FOC_MA, 0x66,
            _bool_byte(svf), *_u16_be(current_ma)
        ])

    @staticmethod
    def modify_om_ma(addr: int, svf: bool, current_ma: int) -> bytes:
        """修改开环模式工作电流 (0x44)

        Args:
            current_ma: 电流 mA (0-6000)
        """
        return _pack([
            addr, Cmd.MODIFY_OM_MA, 0x33,
            _bool_byte(svf), *_u16_be(current_ma)
        ])

    @staticmethod
    def modify_pos_window(addr: int, svf: bool, prw: int) -> bytes:
        """修改位置到达窗口 (0xD1)

        Args:
            prw: 位置到达窗口, 单位 0.1° (默认 8, 即 0.8°)
        """
        return _pack([
            addr, Cmd.MODIFY_POS_WINDOW, 0x07,
            _bool_byte(svf), *_u16_be(prw)
        ])

    @staticmethod
    def write_pid(addr: int, svf: bool,
                  pTkp: int, pBkp: int, vkp: int, vki: int) -> bytes:
        """修改 PID 参数 (0x4A)

        Args:
            pTkp: 梯形曲线位置环比例系数
            pBkp: 直通限速位置环比例系数
            vkp:  速度环比例系数
            vki:  速度环积分系数
        """
        return _pack([
            addr, Cmd.WRITE_PID, 0xC3,
            _bool_byte(svf),
            *_u32_be(pTkp), *_u32_be(pBkp),
            *_u32_be(vkp), *_u32_be(vki)
        ])

    # ========== 回零类 ==========

    @staticmethod
    def set_homing_param(addr: int, svf: bool, o_mode: int, o_dir: int,
                         o_vel: int, o_tmo: int,
                         sl_vel: int, sl_ma: int, sl_ms: int,
                         potf: bool) -> bytes:
        """设置回零参数 (0x4C, 20字节)

        Args:
            o_mode: 回零模式 (0=就近, 1=单向, 2=无限位碰撞, 3=限位开关)
            o_dir:  回零方向 (0=CW, 1=CCW)
            o_vel:  回零速度 RPM
            o_tmo:  回零超时时间 ms
            sl_vel: 无限位碰撞检测转速 RPM
            sl_ma:  无限位碰撞检测电流 mA
            sl_ms:  无限位碰撞检测时间 ms
            potf:   上电自动触发回零
        """
        return _pack([
            addr, Cmd.SET_HOMING_PARAM, 0xAE,
            _bool_byte(svf),
            _u8(o_mode), _u8(o_dir),
            *_u16_be(o_vel),
            *_u32_be(o_tmo),
            *_u16_be(sl_vel),
            *_u16_be(sl_ma),
            *_u16_be(sl_ms),
            _bool_byte(potf)
        ])

    @staticmethod
    def set_single_zero(addr: int, svf: bool) -> bytes:
        """设置单圈回零的零点位置 (0x93)"""
        return _pack([addr, Cmd.SET_SINGLE_ZERO, 0x88, _bool_byte(svf)])

    @staticmethod
    def trig_homing(addr: int, o_mode: int, snf: bool = False) -> bytes:
        """触发回零 (0x9A)

        Args:
            o_mode: 回零模式 (0=就近, 1=单向, 2=无限位碰撞, 3=限位开关)
            snf: 多机同步标志
        """
        return _pack([
            addr, Cmd.TRIG_HOMING, _u8(o_mode), _bool_byte(snf)
        ])

    @staticmethod
    def intrpt_homing(addr: int) -> bytes:
        """强制中断退出回零操作 (0x9C)"""
        return _pack([addr, Cmd.INTRPT_HOMING, 0x48])


# ==================== 响应解析类 ====================
class EmmV5Parser:
    """Emm_V5 响应帧解析"""

    @staticmethod
    def parse_uint16(data: bytes, offset: int = 1) -> int:
        """从响应中解析 16 位无符号整数 (大端)"""
        if len(data) < offset + 2:
            return 0
        return (data[offset] << 8) | data[offset + 1]

    @staticmethod
    def parse_int16(data: bytes, offset: int = 1) -> int:
        """从响应中解析 16 位有符号整数 (大端)"""
        val = EmmV5Parser.parse_uint16(data, offset)
        if val >= 0x8000:
            val -= 0x10000
        return val

    @staticmethod
    def parse_uint32(data: bytes, offset: int = 1) -> int:
        """从响应中解析 32 位无符号整数 (大端)"""
        if len(data) < offset + 4:
            return 0
        return (data[offset] << 24) | (data[offset + 1] << 16) | \
               (data[offset + 2] << 8) | data[offset + 3]

    @staticmethod
    def parse_int32(data: bytes, offset: int = 1) -> int:
        """从响应中解析 32 位有符号整数 (大端)"""
        val = EmmV5Parser.parse_uint32(data, offset)
        if val >= 0x80000000:
            val -= 0x100000000
        return val

    @staticmethod
    def parse_position(data: bytes) -> tuple:
        """解析位置回复 (0x36 实时位置)

        回复格式: [addr][0x36][dir][pos(4B)][0x6B]
        角度 = pos * 360.0 / 65536.0

        Returns:
            (angle_deg, direction): 角度(°)和方向(0=正,1=负)
        """
        if len(data) < 7:
            return 0.0, 0
        direction = data[2]
        pos = EmmV5Parser.parse_uint32(data, 3)
        angle = pos * 360.0 / 65536.0
        if direction:
            angle = -angle
        return angle, direction

    @staticmethod
    def parse_speed(data: bytes) -> int:
        """解析转速回复 (0x35)

        回复格式: [addr][0x35][dir][vel(2B)][0x6B]
        """
        if len(data) < 5:
            return 0
        direction = data[2]
        vel = EmmV5Parser.parse_uint16(data, 3)
        if direction:
            vel = -vel
        return vel

    @staticmethod
    def parse_vbus(data: bytes) -> float:
        """解析总线电压回复 (0x24)
        单位: 0.1V
        """
        if len(data) < 4:
            return 0.0
        return EmmV5Parser.parse_uint16(data, 1) * 0.1

    @staticmethod
    def parse_cpha(data: bytes) -> int:
        """解析相电流回复 (0x27)
        单位: mA
        """
        if len(data) < 4:
            return 0
        return EmmV5Parser.parse_uint16(data, 1)

    @staticmethod
    def parse_encl(data: bytes) -> int:
        """解析编码器线性化值回复 (0x31)
        """
        if len(data) < 4:
            return 0
        return EmmV5Parser.parse_uint16(data, 1)

    @staticmethod
    def parse_tpos(data: bytes) -> float:
        """解析目标位置回复 (0x33)
        单位: 0.1°
        """
        if len(data) < 7:
            return 0.0
        return EmmV5Parser.parse_int32(data, 2) * 0.1

    @staticmethod
    def parse_perr(data: bytes) -> float:
        """解析位置误差回复 (0x37)
        单位: 0.1°
        """
        if len(data) < 7:
            return 0.0
        return EmmV5Parser.parse_int32(data, 2) * 0.1

    @staticmethod
    def parse_flag(data: bytes) -> dict:
        """解析状态标志位 (0x3A)
        返回使能/到位/堵转等状态

        bit0: 使能状态
        bit1: 到位标志
        bit2: 堵转中
        bit3: 堵转保护触发
        bit4: 限位触发
        bit5: 限位触发
        bit7: 过流
        """
        flags = {}
        if len(data) < 3:
            return flags
        val = data[2]
        flags['enabled'] = bool(val & 0x01)
        flags['in_position'] = bool(val & 0x02)
        flags['stalling'] = bool(val & 0x04)
        flags['stall_protect'] = bool(val & 0x08)
        flags['limit_l'] = bool(val & 0x10)
        flags['limit_r'] = bool(val & 0x20)
        flags['over_current'] = bool(val & 0x80)
        return flags

    @staticmethod
    def parse_oflag(data: bytes) -> dict:
        """解析回零状态标志位 (0x3B)

        bit0: 正在回零
        bit1: 回零失败
        """
        flags = {}
        if len(data) < 3:
            return flags
        val = data[2]
        flags['homing'] = bool(val & 0x01)
        flags['homing_failed'] = bool(val & 0x02)
        return flags

    @staticmethod
    def parse_system_state(data: bytes) -> dict:
        """解析系统状态参数 (0x43)
        一次读取所有状态: 电压/电流/位置/速度/误差/编码器/标志位

        注意: 具体格式需根据电机手册确认，此处按常见布局解析
        """
        state = {}
        if len(data) < 30:
            return state
        try:
            # 典型布局 (参考手册):
            # [addr][0x43][vbus(2B)][cbus(2B)][cpha(2B)][encl(2B)]
            # [tpos(4B)][vel(2B)][cpos(4B)][perr(4B)][flag(1B)][oflag(1B)][0x6B]
            state['vbus'] = EmmV5Parser.parse_uint16(data, 2) * 0.1
            state['cbus'] = EmmV5Parser.parse_uint16(data, 4)
            state['cpha'] = EmmV5Parser.parse_uint16(data, 6)
            state['encl'] = EmmV5Parser.parse_uint16(data, 8)
            state['tpos'] = EmmV5Parser.parse_int32(data, 10) * 0.1
            state['vel'] = EmmV5Parser.parse_int16(data, 14)
            state['cpos'] = EmmV5Parser.parse_int32(data, 16) * 0.1
            state['perr'] = EmmV5Parser.parse_int32(data, 20) * 0.1
            flag_val = data[24]
            oflag_val = data[25]
            state['enabled'] = bool(flag_val & 0x01)
            state['in_position'] = bool(flag_val & 0x02)
            state['stalling'] = bool(flag_val & 0x04)
            state['stall_protect'] = bool(flag_val & 0x08)
            state['homing'] = bool(oflag_val & 0x01)
            state['homing_failed'] = bool(oflag_val & 0x02)
        except (IndexError, ValueError):
            pass
        return state

    @staticmethod
    def parse_pid(data: bytes) -> dict:
        """解析 PID 参数回复 (0x21)

        回复格式: [addr][0x21][pTkp(4B)][pBkp(4B)][vkp(4B)][vki(4B)][0x6B]
        """
        pid = {}
        if len(data) < 18:
            return pid
        try:
            pid['pTkp'] = EmmV5Parser.parse_uint32(data, 2)
            pid['pBkp'] = EmmV5Parser.parse_uint32(data, 6)
            pid['vkp'] = EmmV5Parser.parse_uint32(data, 10)
            pid['vki'] = EmmV5Parser.parse_uint32(data, 14)
        except (IndexError, ValueError):
            pass
        return pid

    @staticmethod
    def parse_version(data: bytes) -> dict:
        """解析固件版本回复 (0x1F)

        回复格式: [addr][0x1F][fw_main][fw_sub][hw_main][hw_sub][0x6B]
        """
        ver = {}
        if len(data) < 7:
            return ver
        ver['fw_main'] = data[2]
        ver['fw_sub'] = data[3]
        ver['hw_main'] = data[4]
        ver['hw_sub'] = data[5]
        return ver


# ==================== 单位换算工具 ====================
class UnitConverter:
    """Emm_V5 单位换算工具"""

    @staticmethod
    def pulses_to_angle(pulses: int, microstep: int = 16,
                        motor_type: int = 0) -> float:
        """脉冲数转角度

        Args:
            pulses: 脉冲数
            microstep: 细分数
            motor_type: 电机类型 (0=1.8°, 1=0.9°)
                        1.8° 电机: 一圈 200 步
                        0.9° 电机: 一圈 400 步
        """
        steps_per_rev = 400 if motor_type else 200
        total_steps = steps_per_rev * microstep
        if total_steps == 0:
            return 0.0
        return pulses * 360.0 / total_steps

    @staticmethod
    def angle_to_pulses(angle: float, microstep: int = 16,
                        motor_type: int = 0) -> int:
        """角度转脉冲数"""
        steps_per_rev = 400 if motor_type else 200
        total_steps = steps_per_rev * microstep
        return int(angle * total_steps / 360.0)

    @staticmethod
    def encoder_to_angle(encoder_val: int) -> float:
        """编码器值转角度 (单圈 0-65535)"""
        return encoder_val * 360.0 / 65536.0
