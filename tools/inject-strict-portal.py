#!/usr/bin/env python3

from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
source = root / "workspace/sunshine-dev"

expected = "63d35f702ee9e362e43263742981836ec0710384"

commit = subprocess.check_output(
    ["git", "-C", str(source), "rev-parse", "HEAD"],
    text=True
).strip()

if commit != expected:
    raise SystemExit("Unsupported Sunshine revision")

path = source / "src/platform/linux/portalgrab.cpp"
text = path.read_text()

marker = "// MultiDisplay: strict display selection"

if marker not in text:
    anchor = """      if (use_fallback) {
        BOOST_LOG(info)"""

    replacement = """      if (use_fallback) {
        // MultiDisplay: strict display selection
        if (!display_name.empty() && display_name != "init") {
          BOOST_LOG(error)
            << "MultiDisplay: requested display unavailable: "
            << display_name;
          return -1;
        }

        BOOST_LOG(info)"""

    if text.count(anchor) != 1:
        raise SystemExit("Unexpected Portal fallback anchor")

    path.write_text(text.replace(anchor, replacement, 1))

    print("PASS: strict Portal selection installed")
else:
    print("Strict Portal selection already installed")
