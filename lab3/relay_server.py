#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# relay_server.py —— L5：注册 + 转发（server 当中转站）
# 学号 251006107 姓名 李先宇
# GitHub: https://github.com/lllxxxyyy12345/ComputerNet-experiment

import socket
import struct

HDR = struct.Struct("!BIH")          # 7 字节头：type(1B)+seq(4B)+len(2B)
T_REGISTER, T_REGISTER_ACK, T_FORWARD = 3, 4, 5   # L5 新增的三种消息

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 9001))
print("[relay] 监听 9001")

users = {}    # 用户名 -> 地址（注册表）
back = {}     # 目标地址 -> 上一个发送者地址（把 ACK 送回去）

while True:
    pkt, addr = sock.recvfrom(65535)
    t, seq, ln = HDR.unpack(pkt[:HDR.size])
    payload = pkt[HDR.size:HDR.size + ln]

    if t == T_REGISTER:                      # 注册：记下名字和地址
        name = payload.decode()
        users[name] = addr
        print("[relay] 注册:", name, addr)
        sock.sendto(HDR.pack(T_REGISTER_ACK, 0, 0), addr)

    elif t == T_FORWARD:                     # 转发：按名字查表发出去
        target, _, inner = payload.partition(b"|")
        tgt = users.get(target.decode())
        if tgt is None:
            print("[relay] 目标不在线:", target)
            continue
        back[tgt] = addr                     # 记住谁发给它的，ACK 要原路回去
        sock.sendto(inner, tgt)              # inner 是完整的 L2 包

    else:                                    # ACK 等回包 → 送回上一个发送者
        src = back.get(addr)
        if src:
            sock.sendto(pkt, src)
