"""Send a signed C1 app over trusted local Wi-Fi, with one-shot USB authorization."""
import argparse
import http.client
import ipaddress
from pathlib import Path
import re
import secrets
import time

from serial.tools.list_ports import comports
from p3_wifi import open_board


def upload(link, image):
    if not 8192 <= len(image) <= 0x1D0000 or len(image) % 4096:
        raise ValueError("Expected a signed Aurum C1 application image")
    ticket = secrets.token_hex(16)
    link.reset_input_buffer()
    link.write(b"\nOTA:" + ticket.encode() + b"\n")
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        match = re.search(rb"OTA_READY ([0-9.]+)", link.readline())
        if match:
            address = ipaddress.IPv4Address(match.group(1).decode())
            if not address.is_private or address.is_loopback or address.is_unspecified:
                raise ValueError("Expected a private device address")
            break
    else:
        raise TimeoutError("Check Wi-Fi connection, USB power mode and setup state")
    conn = http.client.HTTPConnection(str(address), 8071, timeout=50)
    try:
        conn.request("POST", "/firmware", body=image, headers={
            "Content-Type": "application/octet-stream", "X-Aurum-Ticket": ticket
        })
        response = conn.getresponse()
        return response.status, response.read(128)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    ports = [p for p in comports() if p.device == args.port and p.vid == 0x303A
             and p.pid == 0x1001 and p.serial_number]
    if len(ports) != 1:
        raise SystemExit("Select the USB Serial/JTAG port of one Aurum C1")
    with open_board(args.port, ports[0].serial_number) as link:
        code, body = upload(link, args.image.read_bytes())
        if code != 200 or body != b'{"accepted":true}':
            raise SystemExit(f"Upload rejected ({code})")
        print("Signature accepted. Waiting for reboot and on-device confirmation.")
        deadline = time.monotonic() + 55
        while time.monotonic() < deadline:
            line = link.readline()
            if b"p7: confirmed slot=" in line:
                print("Self-test passed. New slot confirmed.")
                return
            if b"p7: self-test failed" in line or (b"p7: boot slot=" in line and b"pending=0" in line):
                raise SystemExit("New slot was not confirmed. Check rollback status.")
        raise SystemExit("Confirmation not observed. Check running slot before retrying.")


if __name__ == "__main__":
    main()
