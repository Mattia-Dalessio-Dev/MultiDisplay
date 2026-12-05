#pragma once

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
