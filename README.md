# MultiDisplay

Experimental independent per-client display capture for Sunshine.

> Unofficial, experimental and AI-assisted.
> Not affiliated with or endorsed by the Sunshine maintainers.

## Goal

Allow multiple clients to simultaneously stream different displays
from a single Sunshine instance, enabling wireless extended desktops
using tablets, phones, laptops and other compatible devices.

## Compatibility

- Sunshine v2026.914.233613
- Upstream commit: 63d35f702ee9e362e43263742981836ec0710384
- Initial backend: Linux XDG Portal
- Initial encoder: VAAPI

## Current functionality

- Experimental capture context registry.
- Independent capture contexts for different displays.
- Per-session display assignment.
- Version-specific build-time source transformations.
- Experimental per-client touchscreen and pen device identities.

## Demonstrated functionality

Two clients successfully streamed different virtual monitors
simultaneously from a single Sunshine process:

- iPad Air 4: 2360x1640.
- Samsung Galaxy S25 Ultra: 3120x1440.

Independent PipeWire capture streams were established.

Disconnecting the phone did not interrupt the iPad stream.

## Limitations

- Display routing currently uses hardcoded resolution-based test rules.
- Per-client input identities have compiled but remain runtime-untested.
- Capture context lifecycle and compatibility require further review.
- Mixed KMS and Portal capture is not implemented.
- Persistent Mutter virtual monitors require further simultaneous testing.
- No production-ready configuration interface or installer is available.
- Complete reproducible build instructions are not yet available.

## Repository structure

- core/: independent capture management components.
- compat/: version-specific Sunshine integration.
- tools/: experimental source transformation tools.
- tests/: standalone component tests.

## AI disclosure

This project was developed with substantial assistance from ChatGPT,
including source investigation and implementation.

Compilation and runtime testing were performed by the project maintainer
on physical hardware.

The implementation is not considered production-ready.

## Upstream

https://github.com/SunshineStream/Sunshine

## License

GNU General Public License v3. See LICENSE and NOTICE.
Original upstream copyright notices remain applicable.
