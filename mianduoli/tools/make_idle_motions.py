# -*- coding: utf-8 -*-
"""绵朵莉 待机动作（参考游戏内“一个人站着发呆”的待机表现）。

产出（写入 VTS 模型目录）:
  motions/idle.motion3.json      24s 循环待机主动画（model3 Motions Idle 组，供 Cubism 系运行时读取）
  motions/stretch.motion3.json   6.5s 一次性小伸懒腰（闭眼抬手 + 哈欠）
  motions/greet.motion3.json     6.0s 一次性抬手打招呼（开心眯眼 + 晃头 + 挥手）
  animations/{idle,stretch,greet}.motion3.json
                                 VTube Studio 专用的 animations/ 目录（VTS 的“待机动画 / 一次性动画”
                                 只从这个目录里选）；若目录下已有 mianduoli.vtube.json，会把它备份后
                                 把 FileReferences.IdleAnimation 与 IdleAnimationWhenTrackingLost
                                 设为 "idle.motion3.json"，载入模型即自动循环待机
  mianduoli.model3.json 的 FileReferences.Motions 写入 Idle / Action 分组

参考（B 站实机录像逐帧核对）: 游戏内绵朵莉独处站立时——半睁困倦眼、微微张嘴、
缓慢呼吸与身体轻晃、头慢慢左右转动张望、眨眼很慢、羊耳和蝴蝶结滞后摆动；
开心时双手举起眯眼笑；角色设定胆小嗜睡，所以动作都偏慢、偏软。

用法:
  python tools/make_idle_motions.py              # 只写入 motions/animations + 更新 model3.json
  python tools/make_idle_motions.py --vts        # 另外同步到本机 VTS 已安装的 mianduoli 目录
                                                 # （保留 vtube.json 与 items_pinned_to_model.json，
                                                 #   只更新模型文件并写入待机动画设置）
  python tools/make_idle_motions.py --render     # 另外用 Cubism Core 渲染预览（含物理仿真）到 checks/
"""
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "model", "vts", "mianduoli")
CHECK_DIR = os.path.join(ROOT, "checks")
FPS = 30.0


# ---------------------------------------------------------------------------
#  Easing / envelopes
# ---------------------------------------------------------------------------
def smooth(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def piece(t, keys):
    """Piecewise smoothstep through (time, value) key list."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smooth(t0, t1, t)
    return keys[-1][1]


def window(t, t_in0, t_in1, t_out0, t_out1):
    """0 -> 1 over [t_in0,t_in1], hold, 1 -> 0 over [t_out0,t_out1]."""
    return smooth(t_in0, t_in1, t) * (1.0 - smooth(t_out0, t_out1, t))


def pulse(t, centre, up, hold, down):
    if t < centre - up or t > centre + hold + down:
        return 0.0
    if t < centre:
        return smooth(centre - up, centre, t)
    if t <= centre + hold:
        return 1.0
    return 1.0 - smooth(centre + hold, centre + hold + down, t)


def sin2(t, period, phase=0.0):
    return math.sin(2.0 * math.pi * t / period + phase)


# ---------------------------------------------------------------------------
#  Motion definitions
# ---------------------------------------------------------------------------
def curves_idle(t):
    """24 s seamless loop: sleepy stand -> slow look-around -> stretch & yawn -> happy wave -> settle."""
    tau = 2.0 * math.pi
    # ---- eyes ----
    # 困倦基线不能低于 0.7：眼睛绑定的上睑行程近似线性，0.46 会把虹膜盖到只剩一条缝，
    # 与实机参考（上睫毛只压住虹膜上缘、虹膜仍为完整圆形）不符。0.72 = 轻微困倦半睁，
    # 0.96 = 张望/开心时的完全睁眼。
    eye_base = piece(t, [(0, 0.72), (3.5, 0.72), (4.35, 0.96), (8.9, 0.96),
                         (9.55, 0.96), (10.45, 0.0), (11.75, 0.0), (12.4, 0.74), (13.35, 0.95),
                         (14.3, 0.96), (17.95, 0.96), (19.9, 0.72), (24.0, 0.72)])
    blinks = [2.15, 8.35, 21.55]
    closed = max(pulse(t, c, 0.11, 0.06, 0.16) for c in blinks)
    eye_open = max(0.0, eye_base * (1.0 - closed))
    eye_smile = piece(t, [(0, 0.0), (14.35, 0.0), (14.72, 1.0), (15.55, 1.0), (15.95, 0.0), (24.0, 0.0)])

    # ---- gaze ----
    eb_x = piece(t, [(0, 0.0), (4.3, 0.0), (5.05, -0.85), (6.1, -0.85), (7.25, 0.85), (8.2, 0.85),
                     (9.0, 0.0), (10.0, 0.0), (10.45, -0.05), (11.6, -0.05), (12.3, 0.0),
                     (14.2, 0.0), (15.0, 0.18), (17.5, 0.18), (18.6, 0.0), (24.0, 0.0)])
    eb_y = piece(t, [(0, 0.0), (4.5, 0.0), (5.05, 0.1), (6.1, 0.1), (7.25, 0.32), (8.2, 0.32),
                     (9.0, 0.0), (10.15, 0.0), (10.45, 0.55), (11.6, 0.55), (12.3, 0.0), (24.0, 0.0)])

    # ---- head ----
    look_x = piece(t, [(0, 0.0), (4.2, 0.0), (5.1, -13.5), (6.1, -13.5), (7.3, 13.5), (8.2, 13.5),
                       (9.0, 0.0), (24.0, 0.0)])
    look_z = piece(t, [(0, 0.0), (4.3, 0.0), (5.1, -5.5), (6.1, -5.5), (7.3, 5.5), (8.2, 5.5),
                       (9.0, 0.0), (9.8, 0.0), (10.5, 5.5), (11.5, 5.5), (12.5, 0.0), (24.0, 0.0)])
    look_y = piece(t, [(0, 0.0), (4.3, 0.0), (5.1, -2.5), (6.1, -2.5), (7.3, 2.0), (8.2, 2.0),
                       (9.0, 0.0), (9.8, 0.0), (10.5, 9.0), (11.5, 9.0), (12.5, 0.0),
                       (14.3, 0.0), (15.0, 1.5), (17.3, 1.5), (18.3, 0.0), (24.0, 0.0)])
    wave_win = window(t, 13.95, 14.35, 17.25, 17.85)
    wave_phase = tau * (t - 14.05) / 1.15
    angle_x = look_x + 4.2 * math.sin(tau * (t - 13.95) / 1.1) * window(t, 13.95, 14.35, 17.35, 17.9) + 1.5 * sin2(t, 12.0)
    angle_y = look_y + 1.2 * sin2(t, 8.0, 0.3)
    angle_z = look_z + 7.0 * math.sin(wave_phase) * wave_win + 2.4 * sin2(t, 12.0, 0.5)

    # ---- body ----
    stretch_win = window(t, 9.4, 10.35, 11.45, 12.65)
    body_z = (1.4 * sin2(t, 8.0)
              + piece(t, [(0, 0.0), (4.4, 0.0), (5.2, -1.2), (6.1, -1.2), (7.3, 1.2), (8.2, 1.2), (9.0, 0.0), (24.0, 0.0)])
              + 1.5 * math.sin(wave_phase) * wave_win)
    body_x = 0.7 * sin2(t, 12.0, 1.0)
    body_y = 0.6 * sin2(t, 24.0, 0.6) + piece(t, [(0, 0.0), (9.6, 0.0), (10.5, 2.5), (11.5, 2.5), (12.5, 0.0), (24.0, 0.0)])
    breath = 0.45 + 0.32 * math.sin(tau * t / 4.0 - 0.6) + 0.42 * window(t, 9.45, 10.55, 11.35, 12.05)
    breath = min(1.0, max(0.0, breath))

    # ---- brows / mouth ----
    brow = piece(t, [(0, 0.0), (4.45, 0.0), (5.15, 0.35), (8.2, 0.35), (9.0, 0.0), (9.8, 0.0),
                     (10.5, 0.25), (11.5, 0.25), (12.5, 0.0), (14.3, 0.0), (14.8, 0.5), (17.6, 0.5),
                     (18.6, 0.0), (24.0, 0.0)])
    mouth_open = (0.14 + 0.025 * math.sin(tau * t / 4.0 - 0.3)
                  + piece(t, [(0, 0.0), (9.8, 0.0), (10.5, 0.38), (11.5, 0.38), (12.3, 0.03), (12.8, 0.0),
                              (14.2, 0.0), (14.8, 0.16), (15.6, 0.28), (17.4, 0.26), (18.5, 0.0), (24.0, 0.0)]))
    mouth_open = min(1.0, max(0.0, mouth_open))
    mouth_form = (0.12
                  + piece(t, [(0, 0.0), (9.9, 0.0), (10.5, -0.55), (11.5, -0.55), (12.4, 0.0),
                              (14.2, 0.0), (14.8, 0.65), (17.5, 0.65), (18.6, 0.0), (24.0, 0.0)]))
    mouth_form = min(1.0, max(-1.0, mouth_form))

    # ---- arms ----
    greeting = window(t, 13.95, 14.55, 17.65, 18.45)
    osc = window(t, 14.55, 14.8, 17.3, 17.6)

    def hold_45(t0, t1, t2, t3):
        return window(t, t0, t1, t2, t3)

    stretch_hold = hold_45(9.4, 10.35, 11.45, 12.65)
    arm_l = 9.6 * stretch_hold + 8.8 * greeting
    arm_r = 9.6 * stretch_hold
    elbow_l = 4.8 * stretch_hold + 2.8 * greeting
    elbow_r = 4.8 * stretch_hold
    wrist_l = -4.6 * stretch_hold + greeting * (1.5 + 5.2 * math.sin(tau * (t - 14.6) / 0.46) * osc)
    wrist_r = -4.6 * stretch_hold

    return {
        "ParamAngleX": angle_x, "ParamAngleY": angle_y, "ParamAngleZ": angle_z,
        "ParamEyeLOpen": eye_open, "ParamEyeROpen": eye_open,
        "ParamEyeLSmile": eye_smile, "ParamEyeRSmile": eye_smile,
        "ParamEyeBallX": eb_x, "ParamEyeBallY": eb_y,
        "ParamBrowLY": brow, "ParamBrowRY": brow,
        "ParamMouthOpenY": mouth_open, "ParamMouthForm": mouth_form,
        "ParamBodyAngleZ": body_z, "ParamBodyAngleX": body_x, "ParamBodyAngleY": body_y,
        "ParamBreath": breath,
        "ParamArmL": arm_l, "ParamArmR": arm_r,
        "ParamArmLElbow": elbow_l, "ParamArmRElbow": elbow_r,
        "ParamArmLWrist": wrist_l, "ParamArmRWrist": wrist_r,
    }


def curves_stretch(t):
    """6.5 s one-shot: 双手举高伸懒腰 + 闭眼 + 小哈欠 + 微微后仰，然后松下来。"""
    w = window(t, 0.35, 1.25, 2.65, 3.85)
    eye_close = window(t, 0.75, 1.25, 2.65, 3.15)          # closed plateau at 1
    after_blink = pulse(t, 5.45, 0.12, 0.07, 0.18)
    eye_open = 1.0 - 0.96 * eye_close
    eye_open = max(0.0, eye_open * (1.0 - after_blink))
    smile = 0.0
    arm = 9.6 * w
    elbow = 4.8 * w
    wrist = -4.6 * w
    yawn = piece(t, [(0, 0.0), (1.0, 0.0), (1.45, 0.42), (2.45, 0.42), (3.0, 0.06), (3.4, 0.0), (6.5, 0.0)])
    form = piece(t, [(0, 0.0), (0.9, 0.0), (1.4, -0.5), (2.45, -0.5), (3.0, 0.0), (6.5, 0.0)])
    return {
        "ParamAngleX": 1.2 * sin2(t, 6.5),
        "ParamAngleY": piece(t, [(0, 0.0), (0.5, 0.0), (1.3, 10.0), (2.55, 10.0), (3.6, 0.0), (6.5, 0.0)]),
        "ParamAngleZ": piece(t, [(0, 0.0), (0.4, 0.0), (1.3, 4.0), (2.55, 4.0), (3.6, 0.0), (6.5, 0.0)])
                       + 1.8 * sin2(t, 6.5, 0.4),
        "ParamEyeLOpen": eye_open, "ParamEyeROpen": eye_open,
        "ParamEyeLSmile": smile, "ParamEyeRSmile": smile,
        "ParamEyeBallX": 0.0,
        "ParamEyeBallY": piece(t, [(0, 0.0), (1.0, 0.0), (1.4, 0.5), (2.45, 0.5), (3.1, 0.0), (6.5, 0.0)]),
        "ParamBrowLY": 0.25 * w, "ParamBrowRY": 0.25 * w,
        "ParamMouthOpenY": min(1.0, max(0.0, yawn)),
        "ParamMouthForm": form,
        "ParamBodyAngleZ": 0.8 * sin2(t, 6.5),
        "ParamBodyAngleX": 0.0,
        "ParamBodyAngleY": 2.2 * w,
        "ParamBreath": min(1.0, max(0.0, 0.35 + 0.15 * sin2(t, 3.25, -0.5) + 0.5 * w)),
        "ParamArmL": arm, "ParamArmR": arm,
        "ParamArmLElbow": elbow, "ParamArmRElbow": elbow,
        "ParamArmLWrist": wrist, "ParamArmRWrist": wrist,
    }


def curves_greet(t):
    """6.0 s one-shot: 抬起左手（画面右）打招呼挥手，开心眯眼，头跟着轻轻晃。"""
    raise_w = window(t, 0.35, 0.95, 4.25, 4.95)
    osc = window(t, 0.95, 1.15, 3.85, 4.2)
    smile = piece(t, [(0, 0.0), (0.55, 0.0), (0.9, 1.0), (4.1, 1.0), (4.55, 0.0), (6.0, 0.0)])
    wig = math.sin(2 * math.pi * (t - 0.6) / 1.05) * window(t, 0.6, 0.95, 4.0, 4.6)
    blink = pulse(t, 5.2, 0.11, 0.06, 0.16)
    eye_open = max(0.0, 1.0 * (1.0 - blink))
    mouth_open = piece(t, [(0, 0.0), (0.6, 0.0), (1.0, 0.3), (4.0, 0.28), (4.6, 0.0), (6.0, 0.0)])
    form = piece(t, [(0, 0.0), (0.55, 0.0), (0.95, 0.75), (4.1, 0.7), (4.7, 0.0), (6.0, 0.0)])
    return {
        "ParamAngleX": 3.2 * math.sin(2 * math.pi * (t - 0.6) / 1.05 + 0.6) * window(t, 0.6, 0.95, 4.0, 4.6),
        "ParamAngleY": 1.5 * sin2(t, 3.0) * raise_w,
        "ParamAngleZ": 6.5 * wig + 1.5 * sin2(t, 6.0, 0.3),
        "ParamEyeLOpen": eye_open, "ParamEyeROpen": eye_open,
        "ParamEyeLSmile": smile, "ParamEyeRSmile": smile,
        "ParamEyeBallX": 0.15 * raise_w, "ParamEyeBallY": 0.05 * raise_w,
        "ParamBrowLY": 0.55 * window(t, 0.5, 0.9, 4.15, 4.7),
        "ParamBrowRY": 0.55 * window(t, 0.5, 0.9, 4.15, 4.7),
        "ParamMouthOpenY": mouth_open, "ParamMouthForm": form,
        "ParamBodyAngleZ": 1.3 * wig + 0.6 * sin2(t, 6.0),
        "ParamBodyAngleX": 0.0,
        "ParamBodyAngleY": 0.5 * sin2(t, 6.0, 1.0),
        "ParamBreath": min(1.0, max(0.0, 0.4 + 0.3 * sin2(t, 3.0, -0.8))),
        "ParamArmL": 8.8 * raise_w, "ParamArmR": 0.0,
        "ParamArmLElbow": 2.8 * raise_w, "ParamArmRElbow": 0.0,
        "ParamArmLWrist": raise_w * (1.5 + 5.4 * math.sin(2 * math.pi * (t - 1.0) / 0.46) * osc),
        "ParamArmRWrist": 0.0,
    }


def curves_dance(t):
    """8.0 s 小羊跳舞：双手举到胸前像小爪子、眯眼笑、左右摇摆 + 一秒一拍轻跳；
    中间两次睁眼看向一侧再眯回去（参考游戏内“小羊跳舞”实机片段）。"""
    tau = 2.0 * math.pi
    env = window(t, 0.0, 0.45, 7.45, 8.0)
    beat = tau * t / 2.0            # 2 s 左右摆一次
    bounce = tau * t / 1.0          # 1 s 一次轻跳
    smile = (piece(t, [(0, 1.0), (2.55, 1.0), (2.95, 0.22), (3.55, 0.22), (3.9, 1.0),
                       (5.65, 1.0), (6.05, 0.18), (6.55, 0.18), (6.9, 1.0), (8.0, 1.0)]) * env)
    arm_l = env * (3.0 + 0.9 * math.sin(bounce))
    arm_r = env * (3.0 - 0.9 * math.sin(bounce))
    elbow_l = env * (8.8 + 0.6 * math.cos(bounce))
    elbow_r = env * (8.8 - 0.6 * math.cos(bounce))
    wrist_l = env * (-4.0 + 2.6 * math.sin(bounce + 0.9))
    wrist_r = env * (-4.0 + 2.6 * math.sin(bounce + 0.9 + math.pi))
    return {
        "ParamAngleX": env * 3.0 * math.sin(beat + 0.9),
        "ParamAngleY": env * 2.8 * math.sin(bounce + 0.5),
        "ParamAngleZ": env * (8.2 * math.sin(beat) + 1.0 * math.sin(2.0 * beat)),
        "ParamEyeLOpen": 0.95, "ParamEyeROpen": 0.95,
        "ParamEyeLSmile": smile, "ParamEyeRSmile": smile,
        "ParamEyeBallX": env * 0.08 * math.sin(beat),
        "ParamEyeBallY": env * 0.04 * math.cos(bounce),
        "ParamBrowLY": 0.55 * env, "ParamBrowRY": 0.55 * env,
        "ParamMouthOpenY": env * (0.25 + 0.07 * abs(math.sin(bounce))),
        "ParamMouthForm": 0.82 * env,
        "ParamBodyAngleZ": env * 3.6 * math.sin(beat),
        "ParamBodyAngleX": env * 0.9 * math.cos(beat),
        "ParamBodyAngleY": env * 1.6 * math.sin(bounce),
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.25 * env * math.sin(bounce))),
        "ParamArmL": arm_l, "ParamArmR": arm_r,
        "ParamArmLElbow": elbow_l, "ParamArmRElbow": elbow_r,
        "ParamArmLWrist": wrist_l, "ParamArmRWrist": wrist_r,
    }


def curves_angry(t):
    """4.2 s 生气：压眉眯眼、鼓起嘴“哼”一声扭头不理人（握拳垂在身侧），
    再转回来气呼呼左右跺脚三下、张嘴嚷嚷 + 张手抽动，最后再哼一下回正。"""
    tau = 2.0 * math.pi
    w = window(t, 0.0, 0.30, 3.55, 4.12)
    huff1 = window(t, 0.32, 0.52, 0.98, 1.22)
    huff2 = window(t, 2.95, 3.12, 3.42, 3.65)
    huff = max(huff1, huff2)
    b1 = pulse(t, 1.55, 0.10, 0.05, 0.24)
    b2 = pulse(t, 2.07, 0.10, 0.05, 0.24)
    b3 = pulse(t, 2.59, 0.10, 0.05, 0.24)
    stomp = min(1.4, b1 + b2 + b3)
    alt = b1 - b2 + b3
    wob = window(t, 0.9, 1.2, 2.8, 3.0)
    shout = window(t, 1.25, 1.42, 2.86, 3.02)
    arm_pull = w * (1.0 - 0.3 * stomp - 0.85 * shout * (0.25 + 0.25 * stomp))
    arm_out = min(1.2, stomp + 0.22 * shout)
    return {
        "ParamAngleX": 18.0 * huff + 2.5 * math.sin(tau * t / 1.2) * wob,
        "ParamAngleY": 6.5 * w + 3.6 * stomp - 3.0 * huff,
        "ParamAngleZ": -6.0 * huff1 - 4.0 * huff2 + 6.8 * alt + 2.0 * math.sin(tau * t / 0.9) * wob,
        "ParamEyeLOpen": max(0.56, 1.0 - 0.40 * w + 0.04 * huff - 0.04 * stomp),
        "ParamEyeROpen": max(0.56, 1.0 - 0.40 * w + 0.04 * huff - 0.04 * stomp),
        "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamEyeBallX": 0.65 * huff,
        "ParamEyeBallY": -0.12 * w + 0.05 * huff,
        "ParamBrowLY": -0.45 * w - 0.12 * huff, "ParamBrowRY": -0.45 * w - 0.12 * huff,
        "ParamAngry": w,
        "ParamBodyAngleZ": 4.6 * alt + 1.6 * math.sin(tau * t / 0.8) * wob,
        "ParamBodyAngleX": 0.0,
        "ParamBodyAngleY": 1.1 * stomp - 0.6 * huff,
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.28 * w + 0.22 * stomp + 0.10 * shout)),
        "ParamArmL": -7.0 * arm_pull + 5.0 * arm_out + 2.4 * alt,
        "ParamArmR": -7.0 * arm_pull + 5.0 * arm_out - 2.4 * alt,
        "ParamArmLElbow": -6.5 * arm_pull + 5.5 * arm_out + 1.5 * alt,
        "ParamArmRElbow": -6.5 * arm_pull + 5.5 * arm_out - 1.5 * alt,
        "ParamArmLWrist": 6.5 * arm_pull - 4.0 * arm_out - 2.5 * alt,
        "ParamArmRWrist": 6.5 * arm_pull - 4.0 * arm_out + 2.5 * alt,
    }


def curves_surprised(t):
    """2.8 s 惊讶：微微后仰、挑眉睁大眼、小圆嘴，双手一下抬到嘴边再放下。"""
    tau = 2.0 * math.pi
    pop = smooth(0.10, 0.30, t) * (1.0 - smooth(1.95, 2.55, t))
    jud = window(t, 0.28, 0.38, 0.65, 0.9)
    return {
        "ParamAngleX": 0.0,
        "ParamAngleY": -9.0 * pop,
        "ParamAngleZ": 1.4 * math.sin(tau * t / 0.2) * jud,
        "ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0,
        "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamEyeBallX": 0.0, "ParamEyeBallY": 0.18 * pop,
        "ParamBrowLY": 0.9 * pop, "ParamBrowRY": 0.9 * pop,
        "ParamMouthOpenY": 0.34 * pop,
        "ParamMouthForm": 0.0,
        "ParamBodyAngleZ": -1.2 * pop,
        "ParamBodyAngleX": 0.0,
        "ParamBodyAngleY": -2.2 * pop,
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.36 * pop)),
        "ParamArmL": 2.4 * pop, "ParamArmR": 2.4 * pop,
        "ParamArmLElbow": 8.6 * pop, "ParamArmRElbow": 8.6 * pop,
        "ParamArmLWrist": -4.2 * pop, "ParamArmRWrist": -4.2 * pop,
    }


def curves_scared(t):
    """4.6 s 害怕：闭紧眼、皱眉缩嘴、低头缩肩，双手抱在胸前一直发抖（参考“要下雨了？”）。"""
    tau = 2.0 * math.pi
    w = window(t, 0.0, 0.4, 3.7, 4.45)
    shiver = w * math.sin(tau * t / 0.14)
    return {
        "ParamAngleX": 0.0,
        "ParamAngleY": 7.0 * w + 0.5 * shiver,
        "ParamAngleZ": 3.0 * w + 1.2 * shiver,
        "ParamEyeLOpen": max(0.0, 1.0 - w), "ParamEyeROpen": max(0.0, 1.0 - w),
        "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamEyeBallX": 0.0, "ParamEyeBallY": -0.1 * w,
        "ParamBrowLY": -0.8 * w, "ParamBrowRY": -0.8 * w,
        "ParamMouthOpenY": 0.10 * w + 0.02 * shiver,
        "ParamMouthForm": -1.0 * w + 0.08 * shiver,
        "ParamBodyAngleZ": 1.0 * shiver,
        "ParamBodyAngleX": 0.6 * math.sin(tau * t / 0.19) * w,
        "ParamBodyAngleY": 0.4 * math.sin(tau * t / 0.23) * w,
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.26 * w + 0.08 * math.sin(tau * t / 0.25) * w)),
        "ParamArmL": 1.4 * w, "ParamArmR": 1.4 * w,
        "ParamArmLElbow": 9.2 * w, "ParamArmRElbow": 9.2 * w,
        "ParamArmLWrist": -5.2 * w + 0.8 * shiver, "ParamArmRWrist": -5.2 * w - 0.8 * shiver,
    }


def curves_flustered(t):
    """5.2 s 不知所措：眼睛睁圆、挑眉小 o 嘴，左右慌张张望，双手举在胸前小幅度乱摆。"""
    tau = 2.0 * math.pi
    w = window(t, 0.0, 0.4, 4.25, 5.0)
    look_x = piece(t, [(0, 0.0), (0.4, 0.0), (0.9, -11.5), (1.5, -11.5), (2.0, 11.5), (2.6, 11.5),
                       (3.1, -7.5), (3.6, 0.0), (5.2, 0.0)]) * w
    look_ball = piece(t, [(0, 0.0), (0.4, 0.0), (0.9, -0.65), (1.5, -0.65), (2.0, 0.65), (2.6, 0.65),
                          (3.1, -0.4), (3.6, 0.0), (5.2, 0.0)]) * w
    wob = window(t, 0.4, 0.8, 3.7, 4.25)
    wave = tau * t / 0.42
    return {
        "ParamAngleX": look_x,
        "ParamAngleY": 1.2 * math.sin(tau * t / 1.0) * w,
        "ParamAngleZ": 4.0 * math.sin(tau * t / 0.9) * wob,
        "ParamEyeLOpen": 1.0 - 0.10 * w, "ParamEyeROpen": 1.0 - 0.10 * w,
        "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamEyeBallX": look_ball,
        "ParamEyeBallY": 0.0,
        "ParamBrowLY": 0.35 * w, "ParamBrowRY": 0.35 * w,
        "ParamMouthOpenY": 0.20 * w + 0.03 * math.sin(tau * t / 0.6) * w,
        "ParamMouthForm": -0.45 * w,
        "ParamBodyAngleZ": 1.6 * math.sin(tau * t / 1.1) * w,
        "ParamBodyAngleX": 0.8 * math.sin(tau * t / 0.8) * w,
        "ParamBodyAngleY": 0.0,
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.30 * w + 0.10 * math.sin(tau * t / 0.5) * w)),
        "ParamArmL": 2.8 * w + 0.7 * math.sin(wave), "ParamArmR": 2.8 * w - 0.7 * math.sin(wave),
        "ParamArmLElbow": 8.2 * w + 0.8 * math.cos(wave), "ParamArmRElbow": 8.2 * w - 0.8 * math.cos(wave),
        "ParamArmLWrist": -3.8 * w + 4.0 * math.sin(wave) * w, "ParamArmRWrist": -3.8 * w - 4.0 * math.sin(wave) * w,
    }


def curves_sorry(t):
    """4.4 s 遗憾咩：闭眼皱眉、嘴角下撇，低头道歉，一只手轻轻抬到胸口，随后起来轻摇头。"""
    tau = 2.0 * math.pi
    bow = window(t, 0.0, 0.55, 2.5, 3.4)
    sad = window(t, 0.0, 0.5, 3.5, 4.3)
    shake = window(t, 2.75, 3.0, 3.45, 3.85)
    return {
        "ParamAngleX": 0.0,
        "ParamAngleY": 12.0 * bow + 1.0 * math.sin(tau * t / 2.4) * sad,
        "ParamAngleZ": 3.5 * bow + 3.0 * math.sin(tau * (t - 2.75) / 0.8) * shake,
        "ParamEyeLOpen": max(0.0, 1.0 - 0.98 * sad), "ParamEyeROpen": max(0.0, 1.0 - 0.98 * sad),
        "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamEyeBallX": 0.0, "ParamEyeBallY": -0.2 * sad,
        "ParamBrowLY": -0.75 * sad, "ParamBrowRY": -0.75 * sad,
        "ParamMouthOpenY": 0.0,
        "ParamMouthForm": -1.0 * sad,
        "ParamBodyAngleZ": 1.2 * bow,
        "ParamBodyAngleX": 0.0,
        "ParamBodyAngleY": 0.0,
        "ParamBreath": min(1.0, max(0.0, 0.42 + 0.20 * bow + 0.05 * math.sin(tau * t / 2.2) * sad)),
        "ParamArmL": 2.8 * bow, "ParamArmR": 0.8 * bow,
        "ParamArmLElbow": 8.4 * bow, "ParamArmRElbow": 3.0 * bow,
        "ParamArmLWrist": -4.0 * bow, "ParamArmRWrist": -1.0 * bow,
    }


MOTIONS = [
    # name, group, builder, duration, loop
    ("idle", "Idle", curves_idle, 24.0, True),
    ("stretch", "Action", curves_stretch, 6.5, False),
    ("greet", "Action", curves_greet, 6.0, False),
    ("dance", "Action", curves_dance, 8.0, False),
    ("angry", "Action", curves_angry, 4.2, False),
    ("surprised", "Action", curves_surprised, 2.8, False),
    ("scared", "Action", curves_scared, 4.6, False),
    ("flustered", "Action", curves_flustered, 5.2, False),
    ("sorry", "Action", curves_sorry, 4.4, False),
]


# ---------------------------------------------------------------------------
#  motion3.json writer
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
#  Expressions (.exp3.json，VTS 热键 “设置/移除表情” 读取)
#  只改面部参数（眼/眉/嘴/视线），不锁头身，这样追踪和动作仍可叠加；
#  依据游戏内实机表情片段：困倦、开心、生气、惊讶、害怕、不知所措、遗憾。
# ---------------------------------------------------------------------------
EXPRESSIONS = [
    ("drowsy", "困倦", {
        "ParamEyeLOpen": 0.72, "ParamEyeROpen": 0.72, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": 0.05, "ParamBrowRY": 0.05,
        "ParamMouthOpenY": 0.14, "ParamMouthForm": 0.12,
    }),
    # 所有表情都不写 ParamEyeBallX/Y：VTS 表情优先级 P4 高于追踪 P2，写了就会把眼球锁死。
    ("happy", "开心", {
        "ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0, "ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0,
        "ParamBrowLY": 0.55, "ParamBrowRY": 0.55,
        "ParamMouthOpenY": 0.30, "ParamMouthForm": 0.82,
    }),
    ("angry", "生气", {
        "ParamEyeLOpen": 0.60, "ParamEyeROpen": 0.60, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": -0.45, "ParamBrowRY": -0.45, "ParamAngry": 1.0,
        "ParamMouthOpenY": 0.0, "ParamMouthForm": -1.0,
    }),
    ("surprised", "惊讶", {
        "ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": 0.9, "ParamBrowRY": 0.9,
        "ParamMouthOpenY": 0.34, "ParamMouthForm": 0.0,
    }),
    ("scared", "害怕", {
        "ParamEyeLOpen": 0.0, "ParamEyeROpen": 0.0, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": -0.8, "ParamBrowRY": -0.8,
        "ParamMouthOpenY": 0.12, "ParamMouthForm": -1.0,
    }),
    ("flustered", "不知所措", {
        "ParamEyeLOpen": 0.90, "ParamEyeROpen": 0.90, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": 0.35, "ParamBrowRY": 0.35,
        "ParamMouthOpenY": 0.20, "ParamMouthForm": -0.45,
    }),
    ("sorry", "遗憾", {
        "ParamEyeLOpen": 0.0, "ParamEyeROpen": 0.0, "ParamEyeLSmile": 0.0, "ParamEyeRSmile": 0.0,
        "ParamBrowLY": -0.75, "ParamBrowRY": -0.75,
        "ParamMouthOpenY": 0.0, "ParamMouthForm": -1.0,
    }),
]


def write_expressions(model_dir):
    exp_dir = os.path.join(model_dir, "expressions")
    os.makedirs(exp_dir, exist_ok=True)
    refs = []
    for key, name, params in EXPRESSIONS:
        data = {
            "Type": "Live2D Expression",
            "FadeInTime": 0.35,
            "FadeOutTime": 0.35,
            "Parameters": [{"Id": pid, "Value": float(v), "Blend": "Overwrite"} for pid, v in params.items()],
        }
        with open(os.path.join(exp_dir, f"{key}.exp3.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent="\t")
        refs.append({"Name": name, "File": f"expressions/{key}.exp3.json"})
    return refs


def to_motion3(builder, duration, loop):
    n = int(round(duration * FPS))
    curves, total_seg, total_pts = [], 0, 0
    for pid in sorted(builder(0.0).keys()):
        # 一次性动作与 VTS 追踪同为高优先级：动作里写 ParamEyeBall* 会冻结眼球追踪，和嘴部同理。
        if not loop and pid.startswith("ParamEyeBall"):
            continue
        values = [round(float(builder(i / FPS)[pid]), 4) for i in range(n + 1)]
        values[-1] = values[0] if loop else values[-1]
        seg = [0.0, values[0]]
        for i in range(1, n + 1):
            seg.extend([0, round(i / FPS, 4), values[i]])
        curves.append({"Target": "Parameter", "Id": pid, "Segments": seg})
        total_seg += n
        total_pts += n + 1
    return {
        "Version": 3,
        "Meta": {
            "Duration": duration,
            "Fps": FPS,
            "Loop": bool(loop),
            "AreBeziersRestricted": True,
            "FadeInTime": 0.6 if not loop else 0.0,
            "FadeOutTime": 0.6 if not loop else 0.0,
            "CurveCount": len(curves),
            "TotalSegmentCount": total_seg,
            "TotalPointCount": total_pts,
            "UserDataCount": 0,
            "TotalUserDataSize": 0,
        },
        "Curves": curves,
        "UserData": [],
    }


def eval_motion3(data, t):
    """Sample a motion3 dict at time t (linear segments, as written above)."""
    out = {}
    for c in data["Curves"]:
        seg = c["Segments"]
        t0, v = seg[0], seg[1]
        if t <= t0:
            out[c["Id"]] = v
            continue
        val = seg[-1]
        k = 2
        while k + 2 < len(seg) + 0 and k + 2 <= len(seg) - 1 + 0:
            typ, tt, vv = seg[k], seg[k + 1], seg[k + 2]
            if tt >= t:
                frac = (t - t0) / (tt - t0) if tt > t0 else 1.0
                val = v + (vv - v) * frac
                break
            t0, v = tt, vv
            k += 3
        out[c["Id"]] = val
    return out


def set_vtube_idle(vtube_path, idle_file="idle.motion3.json", backup_dir=None):
    """把 VTS 模型配置里的待机动画指向 animations/<idle_file>（先备份原文件）。"""
    with open(vtube_path, encoding="utf-8") as f:
        src = f.read()
    data = json.loads(src)
    fr = data.setdefault("FileReferences", {})
    if fr.get("IdleAnimation") == idle_file and fr.get("IdleAnimationWhenTrackingLost") == idle_file:
        return False
    backup_dir = backup_dir or os.path.join(ROOT, "work", "backup")
    os.makedirs(backup_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"{os.path.basename(vtube_path)}.{stamp}.bak")
    shutil.copyfile(vtube_path, backup_path)
    for key in ("IdleAnimation", "IdleAnimationWhenTrackingLost"):
        pat = re.compile(r'("%s"\s*:\s*)"[^"]*"' % key)
        if pat.search(src):
            src = pat.sub(lambda m: m.group(1) + json.dumps(idle_file), src, count=1)
        else:
            # 旧版配置缺字段时，在 FileReferences 块开头补上
            m = re.search(r'"FileReferences"\s*:\s*\{', src)
            if m:
                insert_at = m.end()
                src = src[:insert_at] + '\n        "%s": %s,' % (key, json.dumps(idle_file)) + src[insert_at:]
    check = json.loads(src)
    assert check["FileReferences"]["IdleAnimation"] == idle_file
    assert check["FileReferences"]["IdleAnimationWhenTrackingLost"] == idle_file
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(vtube_path), suffix=".tmp")
    os.close(fd)
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    os.replace(tmp, vtube_path)
    print("vtube idle ->", idle_file, "| backup:", backup_path)
    return True


def install(model_dir=MODEL_DIR):
    """写入 motions/、animations/ 与 model3.json；目录里有 .vtube.json 时顺带设好默认待机动画。"""
    motions_dir = os.path.join(model_dir, "motions")
    anim_dir = os.path.join(model_dir, "animations")
    os.makedirs(motions_dir, exist_ok=True)
    os.makedirs(anim_dir, exist_ok=True)
    entries = {}
    for name, group, builder, duration, loop in MOTIONS:
        data = to_motion3(builder, duration, loop)
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        for folder in (motions_dir, anim_dir):
            with open(os.path.join(folder, f"{name}.motion3.json"), "w", encoding="utf-8") as f:
                f.write(text)
        e = {"File": f"motions/{name}.motion3.json", "FadeInTime": 0.6 if not loop else 0.0,
             "FadeOutTime": 0.6 if not loop else 0.0}
        entries.setdefault(group, []).append(e)
    matches = [f for f in os.listdir(model_dir) if f.endswith(".model3.json")]
    if len(matches) != 1:
        raise RuntimeError("expected exactly one .model3.json in %s, found %r" % (model_dir, matches))
    stem = matches[0][:-len(".model3.json")]
    model3_path = os.path.join(model_dir, matches[0])
    with open(model3_path, encoding="utf-8") as f:
        m3 = json.load(f)
    m3.setdefault("FileReferences", {})["Motions"] = entries
    m3["FileReferences"]["Expressions"] = write_expressions(model_dir)
    with open(model3_path, "w", encoding="utf-8") as f:
        json.dump(m3, f, ensure_ascii=False, indent="\t")
    vtube = os.path.join(model_dir, f"{stem}.vtube.json")
    if os.path.exists(vtube):
        set_vtube_idle(vtube)
    return entries


def vts_models_dir():
    """本机 VTube Studio 的 Live2DModels 目录（从 Al2d 的 al2d.toml 读取）。"""
    sys.path.insert(0, os.path.join(ROOT, "tools", "vendor", "Al2d"))
    os.environ.setdefault("AL2D_ROOT", os.path.join(ROOT, "tools", "vendor", "Al2d"))
    from al2d import config  # noqa: E402
    return config.need("vts_models")


def install_to_vts():
    """把运行所需文件同步到已安装的 VTS 模型目录，并写入默认待机动画。

    只覆盖模型运行文件（moc3/model3/cdi3/physics3/贴图/motions/animations），
    原样保留 VTS 自己生成的 mianduoli.vtube.json（除待机动画字段，且先备份）
    与 items_pinned_to_model.json。
    """
    target = os.path.join(vts_models_dir(), "mianduoli")
    if not os.path.isdir(target):
        raise SystemExit("VTS model folder not found: %s" % target)
    os.makedirs(target, exist_ok=True)
    for name in os.listdir(MODEL_DIR):
        if name in ("mianduoli.vtube.json", "items_pinned_to_model.json"):
            continue
        src = os.path.join(MODEL_DIR, name)
        dst = os.path.join(target, name)
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copyfile(src, dst)
    entries = install(target)
    print("synced to VTS:", target)
    return target, entries


# ---------------------------------------------------------------------------
#  Preview rendering (Cubism Core + Al2d pendulum simulation for the hair params)
# ---------------------------------------------------------------------------
def render_preview():
    sys.path.insert(0, os.path.join(ROOT, "tools", "vendor", "Al2d"))
    from PIL import Image, ImageDraw
    from al2d import l2dcore, physics, pipeline  # noqa: E402

    model, textures = pipeline.load(os.path.join(MODEL_DIR, "mianduoli.model3.json"))
    phys = json.load(open(os.path.join(MODEL_DIR, "mianduoli.physics3.json"), encoding="utf-8"))
    ranges = {pid: (float(lo), float(hi)) for pid, lo, hi in zip(model.param_ids, model.param_min, model.param_max)}
    sim = physics.Simulation(phys, ranges)

    idle_data = json.load(open(os.path.join(MODEL_DIR, "motions", "idle.motion3.json"), encoding="utf-8"))
    duration = idle_data["Meta"]["Duration"]
    n = int(round(duration * FPS))
    dt = 1.0 / FPS
    # two loops so the pendulum sim is in steady state for the recorded one
    total = 2 * n
    pseries = []
    hair = {"ParamHairSide": [], "ParamHairFront": [], "ParamHairBack": []}
    for i in range(total + 1):
        t = (i / FPS) % duration
        p = eval_motion3(idle_data, t)
        out = sim.step(p, dt)
        pseries.append(p)
        for k in hair:
            hair[k].append(out.get(k, 0.0))
    # record second loop
    region = (120, 0, 1270, 1740)
    scale = 0.32
    frames = []
    for i in range(n + 1):
        j = n + i
        p = dict(pseries[j])
        for k in hair:
            p[k] = hair[k][j]
        model.pose(p)
        img = l2dcore.render(model, textures, scale=scale, region=region)
        frames.append(img)
    model.reset()
    w, h = frames[0].shape[1], frames[0].shape[0]
    # contact sheet: every 1.5 s
    picks = [int(round(t * FPS)) for t in np.arange(0.0, duration, 1.5)]
    labels = ["%.1fs" % (i / FPS) for i in picks]
    cols = 8
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for k, (idx, lab) in enumerate(zip(picks, labels)):
        x, y = (k % cols) * w, (k // cols) * h
        sheet.paste(Image.fromarray(frames[idx]), (x, y))
        d.rectangle((x, y, x + 52, y + 16), fill=(0, 0, 0))
        d.text((x + 4, y + 2), lab, fill=(255, 255, 0))
    sheet.save(os.path.join(CHECK_DIR, "11_idle_sheet.png"))
    # gif at 12 fps (decimate every 2nd and a half frame index)
    gif_imgs = []
    for i in range(0, n, 4):
        gif_imgs.append(Image.fromarray(frames[i]).quantize(colors=96, method=Image.MEDIANCUT))
    gif_imgs[0].save(os.path.join(CHECK_DIR, "11_idle_preview.gif"), save_all=True, append_images=gif_imgs[1:],
                     duration=int(4000 / FPS), loop=0, optimize=True)
    # one-shot previews (sheet only)
    for name, _group, builder, dur, loop in MOTIONS[1:]:
        data = json.load(open(os.path.join(MODEL_DIR, "motions", f"{name}.motion3.json"), encoding="utf-8"))
        sim = physics.Simulation(phys, ranges)
        n2 = int(round(dur * FPS))
        panels = []
        picks2 = [int(round(t * FPS)) for t in np.linspace(0, dur, 6)]
        cur = {}
        for i in range(n2 + 1):
            p = eval_motion3(data, i / FPS)
            out = sim.step(p, dt)
            if i in picks2:
                pp = dict(p)
                for k in hair:
                    pp[k] = out.get(k, 0.0)
                cur[i] = pp
        for idx in picks2:
            model.pose(cur[idx])
            panels.append(rigkit_labelled(l2dcore.render(model, textures, scale=0.32, region=region),
                                          "%s %.1fs" % (name, idx / FPS)))
        model.reset()
        row = np.concatenate(panels, axis=1)
        l2dcore.save_rgb(os.path.join(CHECK_DIR, f"11_{name}_sheet.png"), row)
    print("rendered idle preview: %d frames, %dx%d" % (len(frames), w, h))


def rigkit_labelled(image, text):
    sys.path.insert(0, os.path.join(ROOT, "tools", "vendor", "Al2d"))
    from al2d import rigkit
    return rigkit.labelled(image, text)


if __name__ == "__main__":
    entries = install()
    print("motions:", {k: [e["File"] for e in v] for k, v in entries.items()})
    if "--vts" in sys.argv:
        install_to_vts()
    if "--render" in sys.argv:
        render_preview()