# Security

**Report vulnerabilities privately to security@dulus.ai.** Please don't open a public issue for a security problem.

A good report includes the app version, your operating system, the steps to reproduce it, and what you expected to happen instead. If you find a way to reach data that isn't yours, stop there and tell us — don't go further.

This repository holds documentation only; there's no source code in it. The same address works for the open-source core, [Dulus](https://github.com/KevRojo/Dulus).

Every report gets the same treatment as any other change to the Dulus desktop app: it's reproduced first, fixed at the root, and pinned with a regression test that fails on the old code.

## VirusTotal reports (v7.0.9)

Report links collected December 1, 2026. All seven SHA-256 values below match the corresponding assets in the official [v7.0.9 release](https://github.com/Dulus-Ai/dulus-updates/releases/tag/v7.0.9).

| File | VirusTotal | Download |
|---|---|---|
| `Dulus-7.0.9-windows-setup.exe` | [View report](https://www.virustotal.com/gui/file/508c78ffa089b1175475a81431731e746efd2e80b9d5ef70642b03cbd543a3f8) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-windows-setup.exe) |
| `Dulus-7.0.9-linux-amd64.deb` | [View report](https://www.virustotal.com/gui/file/ca351cd277badcd0729b428626d265912c5866d64b3b7dcef6b7654e6e7253cf) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-linux-amd64.deb) |
| `Dulus-7.0.9-linux-arm64.deb` | [View report](https://www.virustotal.com/gui/file/0e474db75458c7a0490664349ff8f3e7eb912d45d3db8dc7a87af788e272bf22) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-linux-arm64.deb) |
| `Dulus-7.0.9-linux-arm64.tar.gz` | [View report](https://www.virustotal.com/gui/file/6d5778d4ad9aca24587defc8db1066ef7c0ac7a0c50dfa396b1fad9aa3426dae) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-linux-arm64.tar.gz) |
| `Dulus-7.0.9-linux.tar.gz` | [View report](https://www.virustotal.com/gui/file/47d249ea4012c7a41925c2b0ad1867620ba4fd8ed519f15002efe4d9c9d3b945) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-linux.tar.gz) |
| `Dulus-7.0.9-macos-x86_64.dmg` | [View report](https://www.virustotal.com/gui/file/9eb563ab2bb58c60b19aebd4509577949eb72cfb53626d87e5e1e3669996eaeb) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-macos-x86_64.dmg) |
| `Dulus-7.0.9-macos-x86_64.pkg` | [View report](https://www.virustotal.com/gui/file/277e428770db51275793a0bc32866398f25e056241c9293a27a64450aa4c1e23) | [Exact file](https://github.com/Dulus-Ai/dulus-updates/releases/download/v7.0.9/Dulus-7.0.9-macos-x86_64.pkg) |

<details>
<summary>SHA-256 checksums</summary>

```text
508c78ffa089b1175475a81431731e746efd2e80b9d5ef70642b03cbd543a3f8  Dulus-7.0.9-windows-setup.exe
ca351cd277badcd0729b428626d265912c5866d64b3b7dcef6b7654e6e7253cf  Dulus-7.0.9-linux-amd64.deb
0e474db75458c7a0490664349ff8f3e7eb912d45d3db8dc7a87af788e272bf22  Dulus-7.0.9-linux-arm64.deb
6d5778d4ad9aca24587defc8db1066ef7c0ac7a0c50dfa396b1fad9aa3426dae  Dulus-7.0.9-linux-arm64.tar.gz
47d249ea4012c7a41925c2b0ad1867620ba4fd8ed519f15002efe4d9c9d3b945  Dulus-7.0.9-linux.tar.gz
9eb563ab2bb58c60b19aebd4509577949eb72cfb53626d87e5e1e3669996eaeb  Dulus-7.0.9-macos-x86_64.dmg
277e428770db51275793a0bc32866398f25e056241c9293a27a64450aa4c1e23  Dulus-7.0.9-macos-x86_64.pkg
```

</details>

The Windows installer report recorded on December 1, 2026 showed 0/51 detections. For the other files, follow the individual reports for their current results; no score is inferred from the Windows scan. These reports cover only the exact files listed, not other versions, formats or architectures.

This is antivirus scan evidence, not an independent security audit, Authenticode signing certification, blanket ESET approval, or a guarantee that software is risk-free. Keep security protection enabled. If a product blocks an installer, send the exact detection name, version, download URL and SHA-256 to `security@dulus.ai`; do not bypass the warning solely because of a scan report.
