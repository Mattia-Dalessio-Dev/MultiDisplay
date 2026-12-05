#!/usr/bin/env python3

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "workspace/sunshine-dev"
EXPECTED = "63d35f702ee9e362e43263742981836ec0710384"

commit = subprocess.check_output(
    ["git", "-C", str(SOURCE), "rev-parse", "HEAD"],
    text=True
).strip()

if commit != EXPECTED:
    raise SystemExit(f"Unsupported Sunshine commit: {commit}")

path = SOURCE / "src/stream.cpp"
original = path.read_text()

marker = "// MultiDisplay: client identity hook"

if marker in original:
    print("Client identity hook already installed")
    raise SystemExit(0)

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected injection anchor: {old}")
    return text.replace(old, new, 1)

modified = replace_once(
    original,
    '#include "config.h"',
    '#include "config.h"\n#include "crypto.h"'
)

modified = replace_once(
    modified,
    "    video::capture(session->mail, session->config.monitor, session);",
    """    // MultiDisplay: client identity hook
    if (!session->client_cert.empty()) {
      const auto fingerprint =
        util::hex_vec(crypto::hash(session->client_cert));

      BOOST_LOG(info) << "MultiDisplay client: " << fingerprint;
    } else {
      BOOST_LOG(warning) << "MultiDisplay: no paired client certificate";
    }

    video::capture(session->mail, session->config.monitor, session);"""
)

path.write_text(modified)

print("PASS: MultiDisplay client identity hook installed")
