# Security

**Report vulnerabilities privately to security@dulus.ai.** Please don't open a public issue for a security problem.

A good report includes the app version, your operating system, the steps to reproduce it, and what you expected to happen instead. If you find a way to reach data that isn't yours, stop there and tell us — don't go further.

This repository holds documentation only; there's no source code in it. The same address works for the open-source core, [Dulus](https://github.com/KevRojo/Dulus).

Every report gets the same treatment as any other change to the Dulus desktop app: it's reproduced first, fixed at the root, and pinned with a regression test that fails on the old code.

## VirusTotal reports (v7.1.0)

Report links collected December 1, 2026. All seven SHA-256 values below match the corresponding assets in the official [v7.1.0 release](https://github.com/Dulus-Ai/dulus-updates/releases/tag/v7.1.0).

| File | VirusTotal | Download |
|---|---|---|
| `Dulus-7.1.0-windows-setup.exe` | [View report](https://www.virustotal.com/gui/file/c9efbb6c181df888ceec1e74abba52863f1542b016b5498bc458a1f462a53aae) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-windows-setup.exe) |
| `Dulus-7.1.0-linux-amd64.deb` | [View report](https://www.virustotal.com/gui/file/179df04203cb34de1907158374f3919234a75ffbf9cc3897de06f894ac05a7fc) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-linux-amd64.deb) |
| `Dulus-7.1.0-linux-arm64.deb` | [View report](https://www.virustotal.com/gui/file/6fca065248644fb8896065de4e641603ec28a53baa0472fdfba3c1d64f5cfe20) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-linux-arm64.deb) |
| `Dulus-7.1.0-linux-arm64.tar.gz` | [View report](https://www.virustotal.com/gui/file/7c02969a3a27fbbc34770b83a543d2fa2ccd404be40f83a887080a265b1f6a5c) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-linux-arm64.tar.gz) |
| `Dulus-7.1.0-linux.tar.gz` | [View report](https://www.virustotal.com/gui/file/e4e991467d4023c35fd5be9d677c3702f3bf05823253eca11f8400adf3ae1b42) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-linux.tar.gz) |
| `Dulus-7.1.0-macos-x86_64.dmg` | [View report](https://www.virustotal.com/gui/file/08ac4473274976520ff5431540144cafac2f3526fb83c47e42075cb15d65e6a2) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-macos-x86_64.dmg) |
| `Dulus-7.1.0-macos-x86_64.pkg` | [View report](https://www.virustotal.com/gui/file/696724c973f204d44e2ddfcdd85203ee13d9412790911d1360a397c694feb711) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.1.0/Dulus-7.1.0-macos-x86_64.pkg) |

<details>
<summary>SHA-256 checksums</summary>

```text
c9efbb6c181df888ceec1e74abba52863f1542b016b5498bc458a1f462a53aae  Dulus-7.1.0-windows-setup.exe
179df04203cb34de1907158374f3919234a75ffbf9cc3897de06f894ac05a7fc  Dulus-7.1.0-linux-amd64.deb
6fca065248644fb8896065de4e641603ec28a53baa0472fdfba3c1d64f5cfe20  Dulus-7.1.0-linux-arm64.deb
7c02969a3a27fbbc34770b83a543d2fa2ccd404be40f83a887080a265b1f6a5c  Dulus-7.1.0-linux-arm64.tar.gz
e4e991467d4023c35fd5be9d677c3702f3bf05823253eca11f8400adf3ae1b42  Dulus-7.1.0-linux.tar.gz
08ac4473274976520ff5431540144cafac2f3526fb83c47e42075cb15d65e6a2  Dulus-7.1.0-macos-x86_64.dmg
696724c973f204d44e2ddfcdd85203ee13d9412790911d1360a397c694feb711  Dulus-7.1.0-macos-x86_64.pkg
```

</details>

The Windows installer report recorded on December 6, 2026 showed 0/54 detections. For the other files, follow the individual reports for their current results; no score is inferred from the Windows scan. These reports cover only the exact files listed, not other versions, formats or architectures.

This is antivirus scan evidence, not an independent security audit, Authenticode signing certification, blanket ESET approval, or a guarantee that software is risk-free. Keep security protection enabled. If a product blocks an installer, send the exact detection name, version, download URL and SHA-256 to `security@dulus.ai`; do not bypass the warning solely because of a scan report.
