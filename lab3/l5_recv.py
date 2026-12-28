#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# l5_recv.py —— L5：注册成某个名字，作为接收方（经 server 转发收文件）
# 用法: python3 l5_recv.py <我的名字>
import socket
import struct
import os
import sys

HDR = struct.Struct("!BIH")          # 7 字节头：type+seq+len
TYPE_DATA, TYPE_HEADER, TYPE_ACK = 0, 1, 2
T_REGISTER = 3                       # L5：注册消息
CHUNK = 1024
RELAY = ("127.0.0.1", 9001)          # 中转 server


def pack(t, seq, payload=b""):
    return HDR.pack(t, seq, len(payload)) + payload


def main():
    me = sys.argv[1]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))            # 自己拿一个端口，注册给 server
    sock.sendto(pack(T_REGISTER, 0, me.encode()), RELAY)
    sock.recvfrom(2048)                    # 等 REGISTER_ACK
    print("[l5-recv]", me, "已注册, 端口", sock.getsockname()[1])

    f = None
    received = set()
    total = 0
    dups = 0
    while True:
        pkt, addr = sock.recvfrom(65535)    # 来自 server 转发
        t, seq, ln = HDR.unpack(pkt[:HDR.size])
        payload = pkt[HDR.size:HDR.size + ln]
        if t == TYPE_HEADER:                # 头块：建文件、记总块数
            name, size, nb = payload.decode().split("|")
            f = open("received_" + os.path.basename(name), "wb")
            received = set()
            total = int(nb)
            print("[l5-recv] 头块:", name, size, nb)
            sock.sendto(pack(TYPE_ACK, 0), addr)
        elif t == TYPE_DATA:
            if seq in received:             # 重复块：不重写
                dups += 1
            else:
                f.seek(seq * CHUNK)         # 按序号定位，乱序也不怕
                f.write(payload)
                received.add(seq)
            sock.sendto(pack(TYPE_ACK, seq), addr)
            if total and len(received) == total:
                f.flush(); f.close()
                print("[l5-recv] 完成: %d 块, 重复 %d" % (len(received), dups))
                break
    sock.close()


if __name__ == "__main__":
    main()
