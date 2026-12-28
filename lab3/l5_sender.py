#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# l5_sender.py —— L5：经 server 转发发文件（注册→转发→等确认）
# 用法: python3 l5_sender.py <我的名字> <目标名字> <文件>
import socket
import struct
import os
import sys
import time

HDR = struct.Struct("!BIH")          # 7 字节头：type+seq+len
TYPE_DATA, TYPE_HEADER, TYPE_ACK = 0, 1, 2
T_REGISTER, T_REGISTER_ACK, T_FORWARD = 3, 4, 5   # L5 新增消息
CHUNK = 1024
TIMEOUT = 2.0
RELAY = ("127.0.0.1", 9001)


def pack(t, seq, payload=b""):
    return HDR.pack(t, seq, len(payload)) + payload


def main():
    me, target, path = sys.argv[1], sys.argv[2], sys.argv[3]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(pack(T_REGISTER, 0, me.encode()), RELAY)   # 先注册自己
    sock.settimeout(2)
    sock.recvfrom(2048)                                    # 等 REGISTER_ACK
    print("[l5]", me, "已注册，发送给", target)

    data = open(path, "rb").read()
    nblocks = (len(data) + CHUNK - 1) // CHUNK
    name = os.path.basename(path)

    def send_block(t, seq, payload=b""):
        inner = pack(t, seq, payload)                          # 原始 L2 包
        pkt = pack(T_FORWARD, 0, target.encode() + b"|" + inner)  # 套 FORWARD 前缀
        while True:
            sock.sendto(pkt, RELAY)
            deadline = time.time() + TIMEOUT
            while time.time() < deadline:
                sock.settimeout(deadline - time.time())
                try:
                    r, _ = sock.recvfrom(65535)                 # server 转回的 ACK
                except socket.timeout:
                    break
                rt, rseq, rln = HDR.unpack(r[:HDR.size])
                if rt == TYPE_ACK and rseq == seq:              # 是我这块的 ACK
                    return
            print("[l5] 块", seq, "超时，重传")

    t0 = time.time()
    meta = ("%s|%d|%d" % (name, len(data), nblocks)).encode()
    send_block(TYPE_HEADER, 0, meta)                       # 头块先走
    for i in range(nblocks):
        send_block(TYPE_DATA, i, data[i * CHUNK:(i + 1) * CHUNK])
    print("[l5] %s -> %s 完成, %d 块, %.2f s" % (name, target, nblocks, time.time() - t0))


if __name__ == "__main__":
    main()
