<!-- ═══════════════════════════════════════════════════════════════════ -->
<!-- 100% GITHUB-NATIVE ANIMATED BANNER — no third-party services       -->
<!-- ═══════════════════════════════════════════════════════════════════ -->

<div align="center">

<svg width="900" height="180" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d1117">
        <animate attributeName="stop-color"
                 values="#0d1117;#161b22;#1f6feb;#0d1117"
                 dur="8s" repeatCount="indefinite"/>
      </stop>
      <stop offset="50%" stop-color="#1f6feb">
        <animate attributeName="stop-color"
                 values="#1f6feb;#39d0ff;#0d1117;#1f6feb"
                 dur="8s" repeatCount="indefinite"/>
      </stop>
      <stop offset="100%" stop-color="#39d0ff">
        <animate attributeName="stop-color"
                 values="#39d0ff;#0d1117;#1f6feb;#39d0ff"
                 dur="8s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
    <linearGradient id="textGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#39d0ff">
        <animate attributeName="stop-color"
                 values="#39d0ff;#ffffff;#3fb950;#39d0ff"
                 dur="6s" repeatCount="indefinite"/>
      </stop>
      <stop offset="100%" stop-color="#1f6feb">
        <animate attributeName="stop-color"
                 values="#1f6feb;#39d0ff;#ffffff;#1f6feb"
                 dur="6s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
  </defs>

  <rect width="900" height="180" rx="18" fill="url(#bgGrad)" opacity="0.95"/>

  <circle cx="80" cy="60" r="6" fill="#39d0ff">
    <animate attributeName="cx" values="80;820;80" dur="10s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.3;1;0.3" dur="3s" repeatCount="indefinite"/>
  </circle>
  <circle cx="400" cy="40" r="4" fill="#3fb950">
    <animate attributeName="cy" values="40;150;40" dur="7s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="1;0.2;1" dur="2s" repeatCount="indefinite"/>
  </circle>
  <circle cx="760" cy="120" r="5" fill="#f85149">
    <animate attributeName="cx" values="760;120;760" dur="12s" repeatCount="indefinite"/>
  </circle>

  <text x="450" y="85" text-anchor="middle"
        font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif"
        font-size="38" font-weight="900" fill="url(#textGrad)">
    SC-IT BOSS
    <animate attributeName="font-size" values="38;40;38" dur="4s" repeatCount="indefinite"/>
  </text>
  <text x="450" y="122" text-anchor="middle"
        font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif"
        font-size="22" font-weight="600" fill="#e6edf3" letter-spacing="6">
    STORAGE MASTER
  </text>
  <text x="450" y="150" text-anchor="middle"
        font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif"
        font-size="13" fill="#8b949e" letter-spacing="3">
    PROFESSIONAL USB · SD · SSD · HDD DIAGNOSTIC TOOL
  </text>
</svg>

<br/>

<!-- Animated typing bar -->
<svg width="700" height="34" xmlns="http://www.w3.org/2000/svg">
  <rect width="700" height="34" rx="17" fill="#161b22"/>
  <rect x="4" y="4" width="0" height="26" rx="13" fill="#1f6feb" opacity="0.4">
    <animate attributeName="width" values="0;692;0" dur="6s" repeatCount="indefinite"/>
  </rect>
  <text x="350" y="22" text-anchor="middle"
        font-family="'Segoe UI',Arial,sans-serif"
        font-size="13" font-weight="600" fill="#39d0ff" letter-spacing="2">
    Write → Read → Verify · SHA-256 · Fake Detection · SMART · Safe by Design
  </text>
</svg>

</div>

---

<div align="center">

### 🏆 Badges

[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows11&logoColor=white)](https://www.microsoft.com/windows)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/Version-1.0.0-1F6FEB?style=for-the-badge)](https://github.com/scitboss/SCITBOSS_STORAGE_MASTER)
[![License](https://img.shields.io/badge/License-MIT-3FB950?style=for-the-badge)](LICENSE)

[![Website](https://img.shields.io/badge/Website-scitboss.com-39D0FF?style=flat-square&logo=googlechrome&logoColor=white)](https://www.scitboss.com)
[![SoftKey Bazar](https://img.shields.io/badge/SoftKey_Bazar-softkeybazar.com-F85149?style=flat-square&logo=shopify&logoColor=white)](https://www.softkeybazar.com)
[![GitHub](https://img.shields.io/badge/GitHub-scitboss-161b22?style=flat-square&logo=github&logoColor=white)](https://github.com/scitboss)

</div>

---

## 📖 Overview

**SC-IT BOSS STORAGE MASTER** is a professional Windows desktop application for diagnosing USB pen drives, SD/microSD cards, SSDs, and HDDs. It detects **fake or counterfeit storage capacity**, verifies **actual usable capacity**, reads **SMART health data**, measures **real read/write speeds**, and generates **professional diagnostic reports** — all while following a strict **zero-data-loss safety policy**.

| Property | Value |
|:---------|:------|
| **Delivery** | Single Python source file (`SCITBOSS_STORAGE_MASTER.py`) |
| **Dependencies** | Python standard library only |
| **Platform** | Windows 10 / Windows 11 |
| **Packaging** | PyInstaller → portable EXE |
| **Theme** | Dark UI with blue & cyan accents |
| **Window Size** | Compact 1000 × 650 |

---

## 🖥️ Application Interface

<div align="center">

### Dashboard

<img src="https://imgup.softkeybazar.com/uploads/1796609317_0ee56ee524e3.png" alt="SC-IT BOSS STORAGE MASTER Dashboard" width="900" />


</div>

### Navigation Pages

| # | Page | Purpose |
|:-:|:-----|:--------|
| 1 | 🏠 **Dashboard** | Device overview with key specification cards |
| 2 | 💾 **Device Information** | Full hardware details: model, serial, firmware, sector size, interface |
| 3 | 🔍 **Fake Storage Test** | Write → Read → Verify with SHA-256 |
| 4 | ❤️ **Storage Health** | SMART-derived health assessment |
| 5 | ⚡ **Speed Benchmark** | Sequential read/write speed measurement |
| 6 | 📊 **SMART Information** | Raw reliability counters from Windows Storage API |
| 7 | 🧮 **Capacity Analysis** | Decimal (SI) vs Binary (IEC) capacity converter |
| 8 | ⚠️ **Experimental Full Test** | Disabled by default — permanent data-loss warning |
| 9 | 📄 **Test Reports** | TXT / CSV / HTML export, copy, open folder |
| 10 | ⚙️ **Settings** | Persistent JSON configuration |
| 11 | ℹ️ **About** | Branding, version, and clickable links |

---

## ✨ Core Features

### 🔌 Device Detection

Automatically detects all connected storage via **PowerShell + WMI** and exposes what Windows actually reports:

- Drive letter, volume label, file system
- Model, serial number, firmware revision
- Connection interface (USB / SATA / NVMe)
- Physical disk index and partition count
- Logical and physical sector size
- Total / used / free capacity

> **Rule:** If Windows cannot retrieve a field, the application displays **`Not Available`** — it never invents hardware data.

---

### 🕵️ Fake Capacity Detection — *Write → Read → Verify*

This is the **most important feature** of the application. It is based on the same principle as H2testw:

1. **Write** — Deterministic SHA-256–derived patterns are written block-by-block into an app-owned directory (`<drive>\.scitboss_test\`).
2. **Flush** — Each file is `fsync`-ed to force the OS to commit to the physical medium.
3. **Manifest** — The per-file expected SHA-256 hash is recorded in a JSON manifest (written atomically, saved periodically for crash recovery).
4. **Read** — Every file is re-read with a configurable buffer size.
5. **Verify** — Each block is re-hashed and compared against the manifest.

**Result Labels**

| Label | Meaning |
|:------|:--------|
| ✅ **No Anomaly Detected** | All tested data verified, full capacity exercised |
| ✅ **Passed Tested Capacity** | All tested data verified, but test was limited by free space |
| ⚠️ **Suspicious Capacity** | 90–99% verified — some blocks failed |
| ⚠️ **Possible Fake Storage** | < 90% verified — counterfeit capacity pattern |
| ❌ **Read/Write Failure** | 0% verified — device is faulty |
| ❓ **Inconclusive** | No test data processed |
| ⏸️ **Test Incomplete** | Test was cancelled or interrupted |

---

```bash
# 1. Clone the repository
git clone https://github.com/scitboss/SCITBOSS_STORAGE_MASTER.git
cd SCITBOSS_STORAGE_MASTER

# 2. Run the application
python SCITBOSS_STORAGE_MASTER.py
```

### 🛡️ Data Safety Policy — *Mandatory*

<div align="center">

> **USER DATA PROTECTION IS MORE IMPORTANT THAN TEST COMPLETION.**

</div>

| ❌ Never | ✅ Always |
|:---------|:----------|
| Format a drive | Write only into `.scitboss_test` |
| Delete user files | Delete only manifest-listed files |
| Overwrite existing files | Preserve failed test files as evidence |
| Modify partitions | Use only free space |
| Modify boot sectors | Require explicit confirmation |
| Write to physical sectors | Show safety margin in settings |

---

### 🧪 Three Test Modes

| Mode | Scope | Data Safety | Use Case |
|:-----|:------|:------------|:---------|
| **A — Safe Quick Test** | Fixed size (100 MB → 4 GB) | ✅ 100% safe | Quick sanity check |
| **B — Advanced Capacity Test** | All free space minus safety margin | ✅ 100% safe | Maximum honest coverage |
| **C — Experimental Full Test** | All addressable sectors | ❌ Disabled by default | Requires admin + warning |

> Mode C is intentionally disabled. A complete physical-capacity test cannot be guaranteed safe without overwriting user data, so the application **refuses to run it** and explains the limitation.

---

### ❤️ SMART Health Diagnostics

Reads **Windows Storage Reliability Counters** for the selected physical disk:

- Health Status, Media Type, Operational Status
- Temperature, Power-On Hours, Start/Stop Cycles
- Read Errors Total, Write Errors Total
- Wear level

Assessment mapping: `Good` → `Warning` → `Critical` → `Unknown`. USB bridges that block SMART return a clear **"SMART Not Available"** message instead of fabricated values.

---

### ⚡ Speed Benchmark

Uses the same safe engine to measure **sequential write** and **sequential read** speed on a temporary test file of the configured size. Live progress bar and final MB/s result.

---

### 🧮 Capacity Analysis

A SI/IEC converter with an explicit explanatory note:
