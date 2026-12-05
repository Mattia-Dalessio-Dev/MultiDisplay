#!/usr/bin/env python3

from pathlib import Path
import subprocess
import shutil

root = Path(__file__).resolve().parents[1]
source = root / "workspace/sunshine-dev"
adapter = root / "compat/sunshine/v2026.914.233613"

expected = "63d35f702ee9e362e43263742981836ec0710384"

commit = subprocess.check_output(
    ["git", "-C", str(source), "rev-parse", "HEAD"],
    text=True
).strip()

if commit != expected:
    raise SystemExit("Unsupported Sunshine revision")

path = source / "src/platform/linux/portalgrab.cpp"
text = path.read_text()

marker = "// MultiDisplay: serialize portal setup"

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected anchor: {old}")
    return text.replace(old, new, 1)

if marker not in text:
    text = replace_once(
        text,
        '#include "pipewire.cpp"',
        '#include "pipewire.cpp"\n'
        '#include "multidisplay_portal_guard.hpp"'
    )

    for signature in (
        "int configure_stream(const std::string &display_name, "
        "int &out_pipewire_fd, uint32_t &out_pipewire_node, "
        "uint64_t &out_pipewire_object_serial "
        "[[maybe_unused]]) override {",

        "std::vector<std::string> portal_display_names() {",
    ):
        text = replace_once(
            text,
            signature,
            signature + "\n"
            "    // MultiDisplay: serialize portal setup\n"
            "    std::lock_guard multidisplay_lock"
            "{multidisplay::sunshine::portal_setup_mutex};"
        )

    shutil.copyfile(
        adapter / "hooks/portal_guard.hpp",
        path.parent / "multidisplay_portal_guard.hpp"
    )

    path.write_text(text)
    print("PASS: Portal setup guard installed")
else:
    print("Portal setup guard already installed")
