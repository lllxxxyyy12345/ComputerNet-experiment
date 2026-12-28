#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# udpclient.py —— UDP 文件传输发送端（L2：序号 + 等 ACK + 超时重传）
# 学号 251006107 姓名 李先宇
# GitHub: https://github.com/lllxxxyyy12345/ComputerNet-experiment
#
# 用法: python3 udpclient.py <文件> [host] [port]
#   默认 127.0.0.1:9000 —— 这是 channel.py 的地址，不是 server 的 9001！

import socket
import struct
import os
import sys
import time

HDR = struct.Struct("!BIH")          # 7 字节头：type(1B)+seq(4B)+len(2B)
TYPE_DATA, TYPE_HEADER, TYPE_ACK = 0, 1, 2
CHUNK = 1024                         # 每块数据 1024 字节
TIMEOUT = 2.0                        # 等 ACK 的超时（秒）


def pack(t, seq, payload=b""):
    """组报文：头 + 负载"""
    return HDR.pack(t, seq, len(payload)) + payload


class Sender:
    def __init__(self, addr):
        self.addr = addr
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # UDP
        self.sends = 0       # 实际发送报文数（含重传）
        self.acks = 0        # 收到的 ACK 数
        self.retrans = 0     # 重传次数

    def send_block(self, t, seq, payload=b""):
        """发一块并等它的 ACK；超时 2 秒就重传"""
        pkt = pack(t, seq, payload)
        while True:
            self.sock.sendto(pkt, self.addr)       # 发到 channel(9000)
            self.sends += 1
            deadline = time.time() + TIMEOUT       # 这一轮等 ACK 的截止时间
            while time.time() < deadline:
                self.sock.settimeout(deadline - time.time())   # 别超时过头
                try:
                    resp, _ = self.sock.recvfrom(65535)        # 收 ACK
                except socket.timeout:
                    break                                       # 超时 -> 重传
                rt, rseq, rln = HDR.unpack(resp[:HDR.size])
                if rt == TYPE_ACK and rseq == seq:             # 是我这块的 ACK
                    self.acks += 1
                    return
            self.retrans += 1
            print("[client] 块 %d 超时，重传" % seq)

    def send_file(self, path):
        data = open(path, "rb").read()                     # 读整个文件
        nblocks = (len(data) + CHUNK - 1) // CHUNK         # 向上取整的块数
        name = os.path.basename(path)
        t0 = time.time()
        # 头块：文件名|字节数|总块数，server 靠它知道建什么文件、收几块算完
        meta = ("%s|%d|%d" % (name, len(data), nblocks)).encode()
        self.send_block(TYPE_HEADER, 0, meta)
        for i in range(nblocks):                           # 逐块发送，每块等 ACK
            self.send_block(TYPE_DATA, i, data[i * CHUNK:(i + 1) * CHUNK])
        dt = time.time() - t0
        print("[client] 文件 %s (%d 字节, %d 块)" % (name, len(data), nblocks))
        print("[client] 发送次数 %d, 收到 ACK %d, 重传 %d, 用时 %.2f s"
              % (self.sends, self.acks, self.retrans, dt))


def main():
    if len(sys.argv) < 2:
        print("用法: python3 udpclient.py <文件> [host] [port]")
        sys.exit(1)
    path = sys.argv[1]
    host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 9000   # 默认打到 channel
    print("[client] 发送 %s -> %s:%d" % (path, host, port))
    Sender((host, port)).send_file(path)


if __name__ == "__main__":
    main()
