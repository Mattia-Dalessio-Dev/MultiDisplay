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

path = source / "src/stream.cpp"
text = path.read_text()

marker = "// MultiDisplay: experimental resolution routing"

anchor = "    video::capture(session->mail, session->config.monitor, session);"

replacement = """    // MultiDisplay: experimental resolution routing
    auto &monitor = session->config.monitor;

    if (monitor.width == 2360 && monitor.height == 1640) {
      monitor.multidisplay_output = "Meta-0";
    } else if (monitor.width == 3120 && monitor.height == 1440) {
      monitor.multidisplay_output = "Meta-1";
    }

    BOOST_LOG(info)
      << "MultiDisplay requested resolution: "
      << monitor.width << "x" << monitor.height
      << " -> "
      << (monitor.multidisplay_output.empty()
          ? "stock capture"
          : monitor.multidisplay_output);

""" + anchor

if marker not in text:
    if text.count(anchor) != 1:
        raise SystemExit("Unexpected capture routing anchor")

    path.write_text(text.replace(anchor, replacement, 1))
    print("PASS: experimental routing installed")
else:
    print("Experimental routing already installed")
