"""Provision a P3 bench board via its native USB port. No credential files."""
import argparse
import time
import tkinter as tk
from tkinter import ttk
import serial
from serial.tools.list_ports import comports


def ask(persistent=False):
    root = tk.Tk()
    root.title("Aurum Desk  ·  P4 持久配网" if persistent else "Aurum Desk  ·  P3 台架配网")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.after(1500, lambda: root.attributes("-topmost", False))
    box = ttk.Frame(root, padding=20)
    box.grid()
    ttk.Label(box, text="连接 2.4 GHz Wi-Fi", font=("Microsoft YaHei UI", 14, "bold")).grid(sticky="w")
    description = ("经 USB 发给当前开发板，连接成功后保存到板上未加密的 NVS。\n请仅在可信设备上使用。本机不保存密码。" if persistent else
                   "仅经 USB 发送到开发板，断电后需重新配网。\n支持 WPA2 个人网络或手机热点。密码不会写入文件。")
    ttk.Label(box, text=description).grid(sticky="w", pady=10)
    ttk.Label(box, text="网络名称（SSID）").grid(sticky="w")
    name = ttk.Entry(box, width=48)
    name.grid(sticky="ew", pady=(4, 10))
    name.focus_set()
    ttk.Label(box, text="Wi-Fi 密码").grid(sticky="w")
    key = ttk.Entry(box, width=48, show="*")
    key.grid(sticky="ew", pady=4)
    note = ttk.Label(box, text="确认后等待固件就绪，再由本机发送。", foreground="#436282")
    note.grid(sticky="w", pady=6)
    result = []

    def confirm(*_):
        ssid, password = name.get().encode(), key.get().encode()
        if not 1 <= len(ssid) <= 32 or not 8 <= len(password) <= 63:
            note.configure(text="网络名称应为 1–32 字节，密码应为 8–63 字节。")
            return
        result.append((b"P4W:" if persistent else b"P3W:") + ssid.hex().encode() + b":" + password.hex().encode() + b"\n")
        root.destroy()

    ttk.Button(box, text="确认配网", command=confirm).grid(sticky="ew", pady=4)
    root.bind("<Return>", confirm)
    root.mainloop()
    return result[0] if result else None


def open_board(port, identity):
    if not any(p.device == port and p.vid == 0x303A and p.pid == 0x1001 and
               p.serial_number == identity for p in comports()):
        raise RuntimeError("USB board changed")
    link = serial.Serial(None, 115200, timeout=.15, write_timeout=2)
    link.port = port
    link.dtr = link.rts = False
    link.open()
    return link


def provision(link, payload):
    ver = payload[:2]
    link.reset_input_buffer()
    link.write(b"\n" + ver + b"?\n")
    until = time.monotonic() + 4
    while time.monotonic() < until:
        response = link.readline()
        if b"P4 USB LOCKED" in response:
            raise RuntimeError("Hold both buttons or BOOT for 4s to enable setup")
        if ver + b" USB READY" in response:
            link.write(payload)
            break
    else:
        raise RuntimeError("Board did not identify itself")
    until = time.monotonic() + 4
    while time.monotonic() < until:
        if ver + b" USB ACCEPTED" in link.readline():
            return
    raise RuntimeError("No acknowledgment")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("port")
    parser.add_argument("--p4", action="store_true", help="Persist on P4 after successful connection")
    args = parser.parse_args()
    port = args.port
    identity = next(p.serial_number for p in comports() if p.device == port)
    if not identity:
        raise RuntimeError("Missing USB serial number")
    payload = ask(args.p4)
    if payload:
        with open_board(port, identity) as link:
            provision(link, payload)
        print("Configuration received. Check connection status on the board.")
