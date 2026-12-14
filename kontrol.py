#!/usr/bin/env python3
"""Depoda sizinti kontrolu: token, ozel anahtar, sifre desenleri."""
import re
import subprocess
import sys

DESENLER = [
    (r"ghp_[A-Za-z0-9]{20,}", "GitHub token"),
    (r"github_pat_[A-Za-z0-9_]{20,}", "GitHub fine-grained token"),
    (r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b", "Telegram bot token"),
    (r"-----BEGIN (RSA |OPENSSH )?PRIVATE KEY-----", "ozel anahtar"),
]


def main():
    dosyalar = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split()
    sorun = []
    for d in dosyalar:
        if d.endswith(".env.example"):
            continue
        try:
            t = open(d, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for desen, ad in DESENLER:
            if re.search(desen, t):
                sorun.append(f"{d}: {ad}")
    if sorun:
        print("\n".join(sorun))
        return 1
    print(f"temiz ({len(dosyalar)} dosya)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
