from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
repo = root / "workspace/sunshine-dev"

expected = "63d35f702ee9e362e43263742981836ec0710384"
actual = subprocess.check_output(
    ["git", "-C", str(repo), "rev-parse", "HEAD"],
    text=True
).strip()

assert actual == expected, "Unsupported Sunshine revision"

changes = {}

def replace(path, old, new):
    p = repo / path
    s = changes.get(p, p.read_text())
    assert s.count(old) == 1, (
        f"Unexpected anchor in {path}: {old[:100]}"
    )
    changes[p] = s.replace(old, new)

# Propagate Sunshine's existing paired-client identity.
replace(
    "src/input.cpp",
    """       platf::feedback_queue_t feedback_queue
""".replace("       platf", "      platf") + "    ):",
    """      platf::feedback_queue_t feedback_queue,
      const std::string &session_id = {}
    ):"""
)

replace(
    "src/input.cpp",
    "platf::allocate_client_input_context(platf_input)",
    "platf::allocate_client_input_context(platf_input, session_id)"
)

replace(
    "src/input.cpp",
    """          mail->queue<platf::gamepad_feedback_msg_t>(mail::gamepad_feedback)
        );""",
    """          mail->queue<platf::gamepad_feedback_msg_t>(mail::gamepad_feedback),
          session_id
        );"""
)

replace(
    "src/platform/common.h",
    "allocate_client_input_context(input_t &input);",
    """allocate_client_input_context(
    input_t &input,
    const std::string &session_id = {}
  );"""
)

replace(
    "src/platform/virtualhid_input.h",
    "explicit client_context_t(input_context_t &input);",
    """explicit client_context_t(
      input_context_t &input,
      const std::string &session_id = {}
    );"""
)

# Preserve both platform implementations.
for path in (
    "src/platform/virtualhid_input.cpp",
    "src/platform/windows/input.cpp"
):
    replace(
        path,
        "explicit client_input_raw_t(input_t &input):",
        """explicit client_input_raw_t(
        input_t &input,
        const std::string &session_id
      ):"""
    )

    replace(
        path,
        "virtualhid {input->virtualhid} {}",
        "virtualhid {input->virtualhid, session_id} {}"
    )

    replace(
        path,
        "allocate_client_input_context(input_t &input) {",
        """allocate_client_input_context(
    input_t &input,
    const std::string &session_id
  ) {"""
    )

    replace(
        path,
        "std::make_unique<client_input_raw_t>(input)",
        "std::make_unique<client_input_raw_t>(input, session_id)"
    )

path = "src/platform/virtualhid_input.cpp"

replace(
    path,
    "client_context_t::client_context_t(input_context_t &input):",
    """client_context_t::client_context_t(
    input_context_t &input,
    const std::string &session_id
  ):"""
)

# Add identity helper to the generated source only.
p = repo / path
changes[p] = '#include "multidisplay_input_identity.hpp"\n' + changes[p]

replace(
    path,
    'options.stable_id = "sunshine-touchscreen";',
    """options.stable_id = "sunshine-touchscreen";
#ifndef _WIN32
      multidisplay::apply_input_identity(
        options, session_id, false
      );
#endif"""
)

replace(
    path,
    'options.stable_id = "sunshine-pen-tablet";',
    """options.stable_id = "sunshine-pen-tablet";
#ifndef _WIN32
      multidisplay::apply_input_identity(
        options, session_id, true
      );
#endif"""
)

header = r'''#pragma once

#include <cstdint>
#include <string>

#include "src/crypto.h"
#include "src/utility.h"

namespace multidisplay {

template<class Options>
void apply_input_identity(
    Options &options,
    const std::string &session_id,
    bool pen
) {
    if (session_id.empty()) {
        return;
    }

    const auto digest = crypto::hash(session_id);
    const auto fingerprint = util::hex_vec(digest);

    const std::uint16_t slot =
        ((static_cast<std::uint16_t>(digest[0]) << 8)
        | digest[1]) & 0x1fff;

    // Experimental local virtual-device product IDs.
    options.profile.product_id =
        static_cast<std::uint16_t>(
            0x8000 + slot * 2 + (pen ? 1 : 0)
        );

    options.stable_id += "-" + fingerprint;
    options.profile.name += " [" + fingerprint.substr(0, 8) + "]";
}

}
'''

hook = (
    root / "compat/sunshine/v2026.914.233613/hooks"
    / "input_identity.hpp"
)

hook.parent.mkdir(parents=True, exist_ok=True)
hook.write_text(header)

changes[
    repo / "src/platform/multidisplay_input_identity.hpp"
] = header

# Only write after all source anchors have been validated.
for p, s in changes.items():
    p.write_text(s)
    print("PASS:", p.relative_to(repo))

print("PASS: per-client input identity injection")
