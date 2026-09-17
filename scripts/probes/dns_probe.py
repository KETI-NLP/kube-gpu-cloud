"""Bounded, credential-free DNS sampler embedded in GPU-zero diagnostic Jobs."""

import datetime
import json
import random
import socket
import struct
import sys
import time
from pathlib import Path


def query(server, name):
    ident = random.randrange(65536)
    question = b"".join(bytes([len(p)]) + p.encode() for p in name.rstrip(".").split("."))
    packet = struct.pack("!6H", ident, 0x100, 1, 0, 0, 0) + question + b"\0\0\1\0\1"
    start = time.monotonic()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(0.5)
        try:
            sock.connect((server, 53))
            sock.send(packet)
            data = sock.recv(4096)
            header = struct.unpack("!6H", data[:12])
            assert header[0] == ident and header[1] & 0x8000
            result = {"rcode": header[1] & 15, "answers": header[3], "wire_hex": data.hex()}
        except (OSError, ValueError, AssertionError, struct.error) as error:
            result = {"error": type(error).__name__}
    return {"server": server, "duration_ms": round((time.monotonic() - start) * 1000, 2), **result}


def main(config):
    print(
        "DNS_START " + json.dumps({"resolv_conf": Path("/etc/resolv.conf").read_text()}), flush=True
    )
    for seq in range(50):
        sample = {"seq": seq, "at": datetime.datetime.now(datetime.UTC).isoformat()}
        sample["dns"] = [query(server, config["fqdn"]) for server in config["servers"]]
        # Both forms used by the platform and the absolute cluster name are observed.
        sample["resolver"] = []
        for name in [config["short"], config["fqdn"] + "."]:
            start = time.monotonic()
            try:
                result = {"addresses": sorted({a[4][0] for a in socket.getaddrinfo(name, 29500)})}
            except OSError as error:
                result = {"error": type(error).__name__, "errno": error.errno}
            sample["resolver"].append(
                {"name": name, "ms": round((time.monotonic() - start) * 1000, 2), **result}
            )
        try:
            with socket.create_connection(
                (config["fqdn"] + ".", 29500), timeout=0.25
            ) as connection:
                sample["tcp"] = connection.recv(5).decode()
        except OSError as error:
            sample["tcp"] = {"error": type(error).__name__}
        print("DNS_SAMPLE " + json.dumps(sample), flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main(json.loads(sys.argv[1]))
