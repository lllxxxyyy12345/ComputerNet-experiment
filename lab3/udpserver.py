#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# udpserver.py —— UDP 文件传输接收端（L2：序号 + ACK + 去重）
# 学号 251006107 姓名 李先宇
# GitHub: https://github.com/lllxxxyyy12345/ComputerNet-experiment
#
# 报文格式（网络字节序 "!BIH" = 7 字节头）：
#   type 1B: 0=数据块 1=头块 2=ACK
#   seq  4B: 数据块号（从 0 开始）；ACK 里是被确认的块号
#   len  2B: 负载字节数
# 头块负载: b"文件名|文件字节数|总块数"

import socket
import struct
import os

HOST = "0.0.0.0"                     # 监听所有网卡
PORT = 9001                          # 真 server 的端口
HDR = struct.Struct("!BIH")          # 7 字节头：type(1B)+seq(4B)+len(2B)
TYPE_DATA, TYPE_HEADER, TYPE_ACK = 0, 1, 2
CHUNK = 1024                         # 每块 1024 字节


def pack(t, seq, payload=b""):
    """组报文：头 + 负载"""
    return HDR.pack(t, seq, len(payload)) + payload


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)   # UDP
    sock.bind((HOST, PORT))                                   # 必须先 bind
    print("[server] 监听 %s:%d" % (HOST, PORT))

    f = None
    received = set()      # 已收到的块号，用来判重
    total_blocks = 0
    acks = 0
    dups = 0

    while True:
        pkt, addr = sock.recvfrom(65535)          # 收一个数据报
        t, seq, ln = HDR.unpack(pkt[:HDR.size])   # 拆 7 字节头
        payload = pkt[HDR.size:HDR.size + ln]     # 头后面的负载

        if t == TYPE_HEADER:                      # 头块：建文件、记块数
            name, size, nb = payload.decode().split("|")
            f = open("received_" + os.path.basename(name), "wb")
            received = set()
            total_blocks = int(nb)
            print("[server] 头块: 文件=%s 大小=%s 块数=%s" % (name, size, nb))
            sock.sendto(pack(TYPE_ACK, 0), addr)
            acks += 1

        elif t == TYPE_DATA:
            if seq in received:                   # 重复块：只回 ACK，不重写
                dups += 1
                print("[server] 重复块 %d -> 只回 ACK，不重写" % seq)
            else:
                f.seek(seq * CHUNK)               # 按序号定位，乱序也不会写坏
                f.write(payload)
                received.add(seq)
                print("[server] 收到块 %d (%d 字节)" % (seq, ln))
            sock.sendto(pack(TYPE_ACK, seq), addr)   # 回 ACK：我收到了第 seq 块
            acks += 1
            if total_blocks and len(received) == total_blocks:
                f.flush()
                f.close()
                print("[server] 完成: %d 块, ACK %d, 重复 %d"
                      % (len(received), acks, dups))
                break

    sock.close()


if __name__ == "__main__":
    main()
