#!/usr/bin/env python3

from pathlib import Path
import subprocess
import shutil

root = Path(__file__).resolve().parents[1]
source = root / "workspace/sunshine-dev"

expected = "63d35f702ee9e362e43263742981836ec0710384"

commit = subprocess.check_output(
    ["git", "-C", str(source), "rev-parse", "HEAD"],
    text=True
).strip()

if commit != expected:
    raise SystemExit("Unsupported Sunshine revision")

video = source / "src/video.cpp"
header = source / "src/video.h"

v = video.read_text()
h = header.read_text()

if "// MultiDisplay: capture registry" in v:
    raise SystemExit("Capture hook already installed")

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected anchor: {old}")
    return text.replace(old, new, 1)

import re

h, count = re.subn(
    r"(struct config_t \{.*?)(\n  \};)",
    lambda m: m[1] + "\n    std::string multidisplay_output {};" + m[2],
    h,
    count=1,
    flags=re.S
)
assert count == 1

v = '#include "multidisplay/capture_registry.hpp"\n' + v

anchor = "  // Keep a reference counter to ensure"

if v.count(anchor) != 1:
    raise RuntimeError("Unexpected capture registry anchor")

v = v.replace(
    anchor,
    """  // MultiDisplay: capture registry
  static multidisplay::CaptureRegistry<capture_thread_async_ctx_t>
    multidisplay_registry;

""" + anchor,
    1
)

# Select the requested monitor instead of the global output.
v = replace_once(
    v,
    """    refresh_displays(encoder.platform_formats->dev_type, display_names, display_p);
    auto disp = platf::display""",
    """    const auto assigned_output =
      capture_ctxs.front().config.multidisplay_output;

    if (assigned_output.empty()) {
      refresh_displays(encoder.platform_formats->dev_type, display_names, display_p);
    } else {
      display_names = {assigned_output};
      display_p = 0;
      BOOST_LOG(info) << "MultiDisplay capture worker: " << assigned_output;
    }

    auto disp = platf::display"""
)

# Limit changes to the asynchronous worker.
start = v.index("  void captureThread(")
end = v.index("  int encode_avcodec(", start)

worker = v[start:end]

worker = worker.replace(
    "if (switch_display_event->peek())",
    "if (assigned_output.empty() && switch_display_event->peek())"
)

worker = replace_once(
    worker,
    """              refresh_displays(encoder.platform_formats->dev_type, display_names, display_p);""",
    """              if (capture_ctxs.empty()) {
                return;
              }

              if (assigned_output.empty()) {
                refresh_displays(encoder.platform_formats->dev_type, display_names, display_p);
              }"""
)

worker = replace_once(
    worker,
    "while (display_wp->use_count() != 1)",
    "while (capture_ctx_queue->running() && display_wp->use_count() != 1)"
)

v = v[:start] + worker + v[end:]

# Acquire an independent worker for explicitly assigned displays.
v = replace_once(
    v,
    """    auto ref = capture_thread_async.ref();
    if (!ref) {
      return;
    }""",
    """    std::shared_ptr<capture_thread_async_ctx_t> assigned_context;

    if (!config.multidisplay_output.empty()) {
      assigned_context = multidisplay_registry.acquire(
        config.multidisplay_output,
        [] {
          auto ctx = std::shared_ptr<capture_thread_async_ctx_t>(
            new capture_thread_async_ctx_t {},
            [](capture_thread_async_ctx_t *p) {
              if (p->capture_thread.joinable()) {
                end_capture_async(*p);
              }
              delete p;
            }
          );

          if (start_capture_async(*ctx) != 0) {
            return std::shared_ptr<capture_thread_async_ctx_t>{};
          }

          return ctx;
        }
      );

      if (!assigned_context) {
        return;
      }
    }

    auto stock_ref = config.multidisplay_output.empty()
      ? capture_thread_async.ref()
      : decltype(capture_thread_async.ref()){};

    auto *ref = assigned_context
      ? assigned_context.get()
      : (stock_ref ? stock_ref.operator->() : nullptr);

    if (!ref) {
      return;
    }"""
)

# Never silently route assigned clients through synchronous capture.
v = replace_once(
    v,
    """    config = resolve_dynamic_range(*chosen_encoder, config);""",
    """    if (!config.multidisplay_output.empty() &&
        !(chosen_encoder->flags & PARALLEL_ENCODING)) {
      BOOST_LOG(error) << "MultiDisplay requires asynchronous capture";
      mail->event<bool>(mail::shutdown)->raise(true);
      return;
    }

    config = resolve_dynamic_range(*chosen_encoder, config);"""
)

# Copy the independent registry into the generated source tree.
destination = source / "src/multidisplay"
destination.mkdir(exist_ok=True)

shutil.copyfile(
    root / "core/include/multidisplay/capture_registry.hpp",
    destination / "capture_registry.hpp"
)

header.write_text(h)
video.write_text(v)

print("PASS: capture registry injection installed")
