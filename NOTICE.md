# NOTICE

This repository contains only independently written build glue, documentation and
patches. It deliberately excludes:

- the Zeratul SPL binary and tag generator sources (vendor),
- the Ingenic SDK, TX-ISP and Zeratul fast-ISP sources (vendor),
- the ATBM6461 firmware and driver binaries (vendor),
- sensor calibration / RISC-V firmware blobs,
- WiFi credentials, MAC addresses, serial numbers and device IDs.

Anyone building an image must supply those from their own SDK/device dump and must
comply with the applicable vendor licences.
