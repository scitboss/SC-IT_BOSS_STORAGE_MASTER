"""
SC-IT BOSS STORAGE MASTER
Professional USB, SD Card, SSD & HDD Diagnostic, Fake Capacity Detection
and Health Testing Software

Developed by SC-IT BOSS
Website:    https://www.scitboss.com
SoftKey:    https://www.softkeybazar.com
GitHub:     https://github.com/scitboss

"""

import os
import sys
import json
import time
import uuid
import math
import shutil
import string
import hashlib
import platform
import threading
import subprocess
import webbrowser
from datetime import datetime
from queue import Queue, Empty

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ----------------------------------------------------------------------------
# CONSTANTS / BRANDING
# ----------------------------------------------------------------------------
APP_NAME = "SC-IT BOSS STORAGE MASTER"
APP_SHORT = "SCITBOSS_STORAGE_MASTER"
DEVELOPER = "SC-IT BOSS"
WEBSITE = "https://www.scitboss.com"
SOFTKEY = "https://www.softkeybazar.com"
GITHUB = "https://github.com/scitboss"
APP_VERSION = "1.0.0"

IS_WINDOWS = platform.system().lower() == "windows"
APP_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".scitboss_storage_master.json")
REPORT_DIR = os.path.join(os.path.expanduser("~"), "SCITBOSS_Reports")
TEST_DIR_NAME = ".scitboss_test"      # application-owned directory on target
TEST_ID_PREFIX = "SCITBOSS_"

# Block sizes used by the verify engine
DEFAULT_BLOCK_SIZE = 1024 * 1024       # 1 MiB
DEFAULT_BUFFER_SIZE = 1024 * 1024      # 1 MiB read buffer

# Colours - dark theme w/ blue & cyan accents
C_BG      = "#0d1117"
C_PANEL   = "#161b22"
C_PANEL2  = "#1c2330"
C_BORDER  = "#2a3441"
C_TEXT    = "#e6edf3"
C_SUBTEXT = "#8b949e"
C_BLUE    = "#1f6feb"
C_CYAN    = "#39d0ff"
C_GREEN   = "#3fb950"
C_YELLOW  = "#d29922"
C_RED     = "#f85149"

DEVICE_TYPES = [
    "USB Pen Drive", "USB Flash Drive", "MicroSD Card", "SD Memory Card",
    "SDHC Card", "SDXC Card", "SATA SSD", "NVMe SSD", "SATA HDD",
    "External HDD", "External SSD", "USB HDD", "USB SSD", "USB Card Reader",
    "Storage Device",
]

MANUFACTURERS = [
    "SanDisk", "Kingston", "Samsung", "Western Digital", "Seagate", "Toshiba",
    "Crucial", "ADATA", "Transcend", "Lexar", "PNY", "Silicon Power", "Corsair",
    "TeamGroup", "SK hynix", "Intel", "Micron", "Hiksemi", "Netac", "ORICO",
    "Sabrent", "Kioxia", "Patriot",
]


# ----------------------------------------------------------------------------
# SMALL HELPERS
# ----------------------------------------------------------------------------
def human_bytes(n):
    if n is None:
        return "N/A"
    n = float(n)
    for unit in ["B", "KB", "MB", "GB", "TB", "PB"]:
        if abs(n) < 1024.0:
            if unit == "B":
                return f"{int(n)} {unit}"
            return f"{n:.2f} {unit}"
        n /= 1024.0
    return f"{n:.2f} PB"


def human_binary(n):
    if n is None:
        return "N/A"
    n = float(n)
    for unit in ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]:
        if abs(n) < 1024.0:
            if unit == "B":
                return f"{int(n)} {unit}"
            return f"{n:.2f} {unit}"
        n /= 1024.0
    return f"{n:.2f} PiB"


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_size_to_bytes(text):
    """Accepts '100MB', '1.5GB', '512 MiB', '1TB' etc. Returns bytes or None."""
    if text is None:
        return None
    s = str(text).strip().upper().replace(" ", "")
    if not s:
        return None
    mult = 1
    for suf, m in [("TIB", 1024**4), ("GIB", 1024**3), ("MIB", 1024**2), ("KIB", 1024),
                   ("TB", 1000**4), ("GB", 1000**3), ("MB", 1000**2), ("KB", 1000),
                   ("B", 1)]:
        if s.endswith(suf):
            mult = m
            s = s[: -len(suf)]
            break
    try:
        return int(float(s) * mult)
    except ValueError:
        return None


def open_url(url):
    try:
        webbrowser.open_new_tab(url)
    except Exception:
        pass


def run_ps(command, timeout=20):
    """Run PowerShell and return stdout text (or '' on any failure)."""
    if not IS_WINDOWS:
        return ""
    try:
        creationflags = 0x08000000  # CREATE_NO_WINDOW
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=timeout,
            creationflags=creationflags,
        )
        if res.returncode == 0:
            return res.stdout
        return ""
    except Exception:
        return ""


# ----------------------------------------------------------------------------
# CONFIGURATION
# ----------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "theme": "Dark",
    "default_test_size": "512MB",
    "block_size_mb": 1,
    "read_buffer_mb": 1,
    "safety_margin_mb": 128,
    "auto_refresh": True,
    "auto_save_reports": False,
    "temp_location": "",      # empty = use target device root
    "speed_unit": "MB/s",
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update({k: v for k, v in data.items() if k in DEFAULT_CONFIG})
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# DEVICE DETECTION  (Windows WMI / PowerShell)
# ----------------------------------------------------------------------------
def detect_devices():
    """
    Return a list of dicts describing currently connected logical storage
    devices that are removable or fixed disks with a drive letter.
    Uses WMI via PowerShell; no fake data is generated.
    """
    devices = []
    if not IS_WINDOWS:
        return devices

    ps = r"""
$ErrorActionPreference='SilentlyContinue'
$out = @()
Get-CimInstance Win32_LogicalDisk | Where-Object { $_.DriveType -in 2,3 } | ForEach-Object {
  $ld = $_
  $letter = $ld.DeviceID
  $part = Get-CimAssociatedInstance -InputObject $ld -Association Win32_LogicalDiskToPartition -ErrorAction SilentlyContinue
  $disk = $null
  $partInfo = $null
  if ($part) {
    $disk = Get-CimAssociatedInstance -InputObject $part -Association Win32_DiskDriveToDiskPartition -ErrorAction SilentlyContinue
    $partInfo = $part
  }
  $obj = [ordered]@{
    DriveLetter = $letter
    VolumeName  = $ld.VolumeName
    FileSystem  = $ld.FileSystem
    SizeBytes   = [int64]$ld.Size
    FreeBytes   = [int64]$ld.FreeSpace
    DriveType   = $ld.DriveType
    DiskModel   = if ($disk) { $disk.Model } else { $null }
    DiskSerial  = if ($disk) { $disk.SerialNumber } else { $null }
    DiskFirmware= if ($disk) { $disk.FirmwareRevision } else { $null }
    DiskInterface = if ($disk) { $disk.InterfaceType } else { $null }
    MediaType   = if ($disk) { $disk.MediaType } else { $null }
    DiskIndex   = if ($disk) { [int]$disk.Index } else { $null }
    Partitions  = if ($disk) { [int]$disk.Partitions } else { $null }
    BytesPerSector = if ($disk) { [int]$disk.BytesPerSector } else { $null }
    PnpDeviceId = if ($disk) { $disk.PNPDeviceID } else { $null }
  }
  $out += [pscustomobject]$obj
}
$out | ConvertTo-Json -Depth 3 -Compress
"""
    text = run_ps(ps, timeout=30).strip()
    if not text:
        return devices
    try:
        data = json.loads(text)
    except Exception:
        return devices
    if isinstance(data, dict):
        data = [data]

    for row in data:
        try:
            letter = (row.get("DriveLetter") or "").strip()
            if not letter or ":" not in letter:
                continue
            size = row.get("SizeBytes") or 0
            free = row.get("FreeBytes") or 0
            if not size or size <= 0:
                continue
            model = row.get("DiskModel") or "Unknown Model"
            serial = (row.get("DiskSerial") or "").strip() or "Not Available"
            fw = (row.get("DiskFirmware") or "").strip() or "Not Available"
            iface = (row.get("DiskInterface") or "").strip() or "Not Available"
            media = (row.get("MediaType") or "").strip()
            pnp = (row.get("PnpDeviceId") or "").strip()
            dtype = classify_device(row.get("DriveType"), media, iface, pnp, model)

            manufacturer, brand = identify_brand(model, serial, pnp)

            devices.append({
                "drive_letter": letter,
                "volume_name": row.get("VolumeName") or "",
                "filesystem": row.get("FileSystem") or "Not Available",
                "size": int(size),
                "free": int(free),
                "used": int(size) - int(free),
                "model": model,
                "serial": serial,
                "firmware": fw,
                "interface": iface,
                "media_type": media or "Not Available",
                "disk_index": row.get("DiskIndex"),
                "partitions": row.get("Partitions"),
                "sector_size": row.get("BytesPerSector") or 512,
                "pnp": pnp,
                "device_type": dtype,
                "manufacturer": manufacturer,
                "brand": brand,
                "path": letter + "\\",
                "drive_type": row.get("DriveType"),
            })
        except Exception:
            continue
    return devices


def classify_device(drive_type, media, iface, pnp, model):
    m = (model or "").upper()
    i = (iface or "").upper()
    p = (pnp or "").upper()
    if "NVME" in m or "NVME" in p:
        return "NVMe SSD"
    if "SD" in m and ("CARD" in m or "SD" in m):
        return "SD Memory Card"
    if "MICRO" in m:
        return "MicroSD Card"
    if drive_type == 2:
        if "CARD READER" in m or "CARDREADER" in m:
            return "USB Card Reader"
        if "SSD" in m:
            return "USB SSD"
        if "HDD" in m:
            return "USB HDD"
        return "USB Flash Drive"
    if drive_type == 3:
        if "SSD" in m:
            return "SATA SSD" if "SATA" in i or i in ("", "NOT AVAILABLE") else "NVMe SSD"
        if "HDD" in m:
            return "SATA HDD"
        return "Storage Device"
    return "Storage Device"


def identify_brand(model, serial, pnp):
    hay = " ".join([model or "", serial or "", pnp or ""]).upper()
    for brand in MANUFACTURERS:
        if brand.upper() in hay:
            return brand, brand
    # heuristics from common controller strings
    hints = {
        "USB DISK": ("Generic", "Generic USB"),
        "FLASH DISK": ("Generic", "Generic Flash"),
        "MASS STORAGE": ("Generic", "Generic Storage"),
    }
    for k, v in hints.items():
        if k in hay:
            return v[0], v[1]
    return "Not Available", "Not Available"


# ----------------------------------------------------------------------------
# SMART / HEALTH
# ----------------------------------------------------------------------------
def get_smart_info(device):
    """
    Attempt to read SMART from Windows for the device's physical disk.
    Returns a dict with keys: available(bool), source(str), values(dict), message(str)
    Never invents values: if unavailable, returns available=False.
    """
    info = {"available": False, "source": "Not Available", "values": {}, "message": ""}
    if not IS_WINDOWS:
        info["message"] = "SMART query requires Windows."
        return info

    disk_index = device.get("disk_index")
    if disk_index is None:
        info["message"] = "Physical disk index unavailable for this device."
        return info

    # Storage Reliability Counters via PowerShell Get-PhysicalDisk / Get-StorageReliabilityCounter
    ps = rf"""
$ErrorActionPreference='SilentlyContinue'
$pd = Get-PhysicalDisk | Where-Object {{ $_.DeviceId -eq {int(disk_index)} }} | Select-Object -First 1
if ($pd) {{
  $rc = $pd | Get-StorageReliabilityCounter
  $obj = [ordered]@{{
    FriendlyName = $pd.FriendlyName
    MediaType    = $pd.MediaType
    HealthStatus = $pd.HealthStatus
    OperationalStatus = ($pd.OperationalStatus -join ',')
    Temperature  = if ($rc) {{ $rc.Temperature }} else {{ $null }}
    PowerOnHours = if ($rc) {{ $rc.PowerOnHours }} else {{ $null }}
    StartStopCycles = if ($rc) {{ $rc.StartStopCycleCount }} else {{ $null }}
    ReadErrorsTotal = if ($rc) {{ $rc.ReadErrorsTotal }} else {{ $null }}
    WriteErrorsTotal= if ($rc) {{ $rc.WriteErrorsTotal }} else {{ $null }}
    ReadLatencyMax  = if ($rc) {{ $rc.ReadLatencyMax }} else {{ $null }}
    WriteLatencyMax = if ($rc) {{ $rc.WriteLatencyMax }} else {{ $null }}
    Wear            = if ($rc) {{ $rc.Wear }} else {{ $null }}
  }}
  $obj | ConvertTo-Json -Compress
}}
"""
    text = run_ps(ps, timeout=20).strip()
    if not text:
        info["message"] = ("SMART / reliability counters are not exposed by Windows "
                           "for this device (common with USB bridges).")
        return info
    try:
        data = json.loads(text)
    except Exception:
        info["message"] = "Could not parse SMART response."
        return info

    values = {}
    label_map = {
        "FriendlyName": "Device",
        "MediaType": "Media Type",
        "HealthStatus": "Health Status",
        "OperationalStatus": "Operational Status",
        "Temperature": "Temperature (°C)",
        "PowerOnHours": "Power-On Hours",
        "StartStopCycles": "Start/Stop Count",
        "ReadErrorsTotal": "Read Errors Total",
        "WriteErrorsTotal": "Write Errors Total",
        "Wear": "Wear",
    }
    for k, lbl in label_map.items():
        v = data.get(k)
        if v is not None and v != "":
            values[lbl] = v
    if values:
        info["available"] = True
        info["source"] = "Windows Storage Reliability Counters"
        info["values"] = values
    else:
        info["message"] = ("Windows did not return usable SMART values for this "
                           "physical disk.")
    return info


def health_assessment(smart):
    """Return (label, colour, notes) from a smart dict."""
    if not smart.get("available"):
        return "Unknown", C_SUBTEXT, smart.get("message", "SMART data unavailable.")
    v = smart.get("values", {})
    notes = []
    status = (str(v.get("Health Status", "")).lower())
    if status in ("healthy", "ok"):
        base = "Good"
    elif status in ("warning",):
        base = "Warning"
    elif status in ("unhealthy", "critical"):
        base = "Critical"
    else:
        base = "Good"

    re = v.get("Read Errors Total")
    we = v.get("Write Errors Total")
    wear = v.get("Wear")
    temp = v.get("Temperature (°C)")

    if isinstance(re, (int, float)) and re > 0:
        notes.append(f"Read errors reported: {re}")
        if base == "Good":
            base = "Warning"
    if isinstance(we, (int, float)) and we > 0:
        notes.append(f"Write errors reported: {we}")
        if base == "Good":
            base = "Warning"
    if isinstance(wear, (int, float)) and wear >= 80:
        notes.append(f"Wear level high: {wear}%")
        base = "Warning"
    if isinstance(temp, (int, float)) and temp >= 60:
        notes.append(f"High temperature: {temp} °C")
        if base == "Good":
            base = "Warning"

    colour = {"Good": C_GREEN, "Warning": C_YELLOW, "Critical": C_RED}.get(base, C_SUBTEXT)
    if not notes:
        notes.append("No issues indicated by available counters.")
    return base, colour, " ".join(notes)


# ----------------------------------------------------------------------------
# TEST ENGINE  (write / read / verify)
# ----------------------------------------------------------------------------
class TestCancelled(Exception):
    pass


class TestEngine:
    """
    Safe write/read/verify engine.  All work happens inside an application-owned
    directory on the target drive.  Only files listed in a verified manifest
    are ever cleaned up.
    """

    def __init__(self, device, block_size=1 << 20, buffer_size=1 << 20, log=None):
        self.device = device
        self.root = device["path"]
        self.test_dir = os.path.join(self.root, TEST_DIR_NAME)
        self.block_size = max(64 * 1024, int(block_size))
        self.buffer_size = max(64 * 1024, int(buffer_size))
        self.log = log or (lambda msg, tag="info": None)
        self.cancel_event = threading.Event()
        self.test_id = TEST_ID_PREFIX + uuid.uuid4().hex[:12]
        self.manifest = {
            "app": APP_NAME,
            "version": APP_VERSION,
            "test_id": self.test_id,
            "device": {
                "drive_letter": device["drive_letter"],
                "model": device["model"],
                "serial": device["serial"],
                "size": device["size"],
            },
            "test_directory": self.test_dir,
            "block_size": self.block_size,
            "files": [],
            "created": now_str(),
            "status": "init",
        }
        self.stats = {
            "written": 0, "read": 0, "verified": 0, "failed": 0,
            "corrupted_blocks": 0, "missing_blocks": 0,
            "write_seconds": 0.0, "read_seconds": 0.0,
            "verified_capacity": 0,
            "errors": [],
        }

    # -- manifest -----------------------------------------------------------
    def manifest_path(self):
        return os.path.join(self.test_dir, f"manifest_{self.test_id}.json")

    def save_manifest(self):
        try:
            os.makedirs(self.test_dir, exist_ok=True)
            tmp = self.manifest_path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.manifest, f, indent=2)
            os.replace(tmp, self.manifest_path())
        except Exception as e:
            self.log(f"Could not save manifest: {e}", "error")

    # -- pattern generation -------------------------------------------------
    def _block_pattern(self, block_index):
        """Deterministic per-block pseudo-random bytes derived from test id."""
        seed = hashlib.sha256(f"{self.test_id}:{block_index}".encode()).digest()
        # Expand seed into full block via repeated SHA-256
        out = bytearray()
        counter = 0
        while len(out) < self.block_size:
            out.extend(hashlib.sha256(seed + counter.to_bytes(8, "big")).digest())
            counter += 1
        return bytes(out[: self.block_size])

    # -- write --------------------------------------------------------------
    def write_test_data(self, total_bytes, progress_cb=None):
        """
        Write total_bytes of test data in block-sized files.
        Returns list of (file_path, size).
        """
        os.makedirs(self.test_dir, exist_ok=True)
        self.manifest["status"] = "writing"
        self.save_manifest()

        total_bytes = int(total_bytes)
        blocks = max(1, math.ceil(total_bytes / self.block_size))
        written = 0
        t0 = time.time()
        files = []

        for bi in range(blocks):
            if self.cancel_event.is_set():
                raise TestCancelled()
            remaining = total_bytes - written
            this_size = min(self.block_size, remaining)
            data = self._block_pattern(bi)[:this_size]
            fname = f"{self.test_id}_blk{bi:05d}.bin"
            fpath = os.path.join(self.test_dir, fname)
            try:
                with open(fpath, "wb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            except Exception as e:
                self.stats["errors"].append(f"Write error on block {bi}: {e}")
                self.log(f"Write error on block {bi}: {e}", "error")
                break

            expected_hash = hashlib.sha256(data).hexdigest()
            self.manifest["files"].append({
                "name": fname,
                "size": this_size,
                "sha256": expected_hash,
                "block_index": bi,
            })
            files.append((fpath, this_size))
            written += this_size
            self.stats["written"] = written
            if progress_cb:
                progress_cb(written, total_bytes)
            # persist manifest every ~32 blocks so recovery is possible
            if bi % 32 == 0:
                self.save_manifest()

        self.stats["write_seconds"] = time.time() - t0
        self.manifest["status"] = "written"
        self.save_manifest()
        return files

    # -- read + verify ------------------------------------------------------
    def verify_test_data(self, progress_cb=None):
        """
        Read every manifest file, hash each block, compare to expected.
        Populates stats.
        """
        self.manifest["status"] = "verifying"
        self.save_manifest()

        files = self.manifest["files"]
        total = sum(f["size"] for f in files) if files else 0
        verified = 0
        corrupted_blocks = 0
        missing_blocks = 0
        read_bytes = 0
        t0 = time.time()

        for i, entry in enumerate(files):
            if self.cancel_event.is_set():
                raise TestCancelled()
            fpath = os.path.join(self.test_dir, entry["name"])
            if not os.path.exists(fpath):
                missing_blocks += 1
                self.stats["errors"].append(f"Missing file: {entry['name']}")
                continue
            try:
                h = hashlib.sha256()
                with open(fpath, "rb") as f:
                    while True:
                        chunk = f.read(self.buffer_size)
                        if not chunk:
                            break
                        read_bytes += len(chunk)
                        h.update(chunk)
                actual = h.hexdigest()
                if actual == entry["sha256"]:
                    verified += entry["size"]
                    self.stats["verified"] = verified
                else:
                    corrupted_blocks += 1
                    self.stats["errors"].append(
                        f"Hash mismatch: {entry['name']}")
            except Exception as e:
                missing_blocks += 1
                self.stats["errors"].append(f"Read error {entry['name']}: {e}")

            if progress_cb:
                progress_cb(i + 1, max(1, len(files)))

        self.stats["read"] = read_bytes
        self.stats["corrupted_blocks"] = corrupted_blocks
        self.stats["missing_blocks"] = missing_blocks
        self.stats["failed"] = total - verified
        self.stats["verified_capacity"] = verified
        self.stats["read_seconds"] = time.time() - t0
        self.manifest["status"] = "verified"
        self.save_manifest()

    # -- cleanup ------------------------------------------------------------
    def cleanup(self):
        """
        Delete ONLY files listed in this engine's manifest and the test dir
        if empty. Refuses to delete anything not owned by this manifest.
        """
        removed = 0
        try:
            for entry in self.manifest.get("files", []):
                fpath = os.path.join(self.test_dir, entry["name"])
                if os.path.abspath(fpath).startswith(os.path.abspath(self.test_dir)):
                    if os.path.exists(fpath):
                        try:
                            os.remove(fpath)
                            removed += 1
                        except Exception as e:
                            self.log(f"Could not remove {fpath}: {e}", "error")
            mpath = self.manifest_path()
            if os.path.exists(mpath):
                try:
                    os.remove(mpath)
                except Exception:
                    pass
            try:
                if os.path.isdir(self.test_dir) and not os.listdir(self.test_dir):
                    os.rmdir(self.test_dir)
            except Exception:
                pass
        finally:
            self.log(f"Cleanup removed {removed} test files.", "info")
        return removed


def estimate_fake_status(device_size, tested_bytes, verified_bytes):
    """
    Produce (label, colour, explanation).
    Never claims authenticity; only reports tested/verified coverage.
    """
    if tested_bytes <= 0:
        return "Inconclusive", C_SUBTEXT, "No test data was processed."
    ratio = verified_bytes / max(1, tested_bytes)
    if ratio >= 0.999:
        # Limited test only: cannot certify full device
        if tested_bytes < device_size * 0.9:
            return ("Passed Tested Capacity", C_GREEN,
                    f"All {human_bytes(verified_bytes)} written data verified. "
                    f"Only {human_bytes(tested_bytes)} of {human_bytes(device_size)} "
                    "was tested, so full physical capacity is not certified.")
        return ("No Anomaly Detected", C_GREEN,
                f"All {human_bytes(verified_bytes)} tested data verified.")
    if ratio >= 0.9:
        return ("Suspicious Capacity", C_YELLOW,
                f"Only {human_bytes(verified_bytes)} of {human_bytes(tested_bytes)} "
                "verified. Some blocks failed.")
    if verified_bytes == 0:
        return ("Read/Write Failure", C_RED,
                "No written data could be verified. Device may be faulty.")
    return ("Possible Fake Storage", C_RED,
            f"Only {human_bytes(verified_bytes)} of {human_bytes(tested_bytes)} "
            "verified. This pattern is consistent with counterfeit capacity.")


# ----------------------------------------------------------------------------
# REPORT GENERATION
# ----------------------------------------------------------------------------
def build_report(device, smart, health, test_stats, fake_status, extra_lines=None):
    lines = []
    lines.append("=" * 66)
    lines.append(APP_NAME)
    lines.append("Developed by " + DEVELOPER)
    lines.append(WEBSITE + "   " + SOFTKEY + "   " + GITHUB)
    lines.append("=" * 66)
    lines.append("Report Generated : " + now_str())
    lines.append("")
    lines.append("-- DEVICE --")
    for k, v in [
        ("Name", device.get("volume_name") or device.get("model")),
        ("Manufacturer", device.get("manufacturer")),
        ("Brand", device.get("brand")),
        ("Model", device.get("model")),
        ("Serial", device.get("serial")),
        ("Firmware", device.get("firmware")),
        ("Device Type", device.get("device_type")),
        ("Physical Disk", device.get("disk_index")),
        ("Drive Letter", device.get("drive_letter")),
        ("Interface", device.get("interface")),
        ("File System", device.get("filesystem")),
        ("Sector Size", device.get("sector_size")),
        ("Reported Capacity", human_bytes(device.get("size"))),
        ("Used", human_bytes(device.get("used"))),
        ("Free", human_bytes(device.get("free"))),
    ]:
        lines.append(f"{k:<18}: {v}")

    lines.append("")
    lines.append("-- SMART --")
    if smart.get("available"):
        lines.append("Source: " + smart.get("source", "N/A"))
        for k, v in smart.get("values", {}).items():
            lines.append(f"{k:<22}: {v}")
    else:
        lines.append("Not available. " + smart.get("message", ""))

    lines.append("")
    lines.append("-- HEALTH --")
    lines.append(f"Assessment: {health[0]}")
    lines.append(health[2])

    if test_stats is not None:
        lines.append("")
        lines.append("-- TEST RESULT --")
        lines.append(f"Written      : {human_bytes(test_stats.get('written', 0))}")
        lines.append(f"Read         : {human_bytes(test_stats.get('read', 0))}")
        lines.append(f"Verified     : {human_bytes(test_stats.get('verified', 0))}")
        lines.append(f"Failed       : {human_bytes(test_stats.get('failed', 0))}")
        lines.append(f"Corrupted    : {test_stats.get('corrupted_blocks', 0)}")
        lines.append(f"Missing      : {test_stats.get('missing_blocks', 0)}")
        ws = test_stats.get("write_seconds", 0) or 0
        rs = test_stats.get("read_seconds", 0) or 0
        if ws > 0:
            lines.append(f"Write Speed  : "
                         f"{human_bytes(test_stats.get('written', 0) / ws)}/s")
        if rs > 0:
            lines.append(f"Read Speed   : "
                         f"{human_bytes(test_stats.get('read', 0) / rs)}/s")
        if fake_status:
            lines.append("")
            lines.append("-- FAKE CAPACITY ASSESSMENT --")
            lines.append(f"Result: {fake_status[0]}")
            lines.append(fake_status[2])

    if extra_lines:
        lines.append("")
        lines.extend(extra_lines)

    lines.append("")
    lines.append("=" * 66)
    lines.append("USER DATA PROTECTION NOTICE:")
    lines.append("This tool only writes/deletes files inside its own test "
                 "directory on the selected device. It never formats, "
                 "overwrites user files, or modifies partitions.")
    lines.append("=" * 66)
    return "\n".join(lines)


def save_report(text, fmt="TXT"):
    try:
        os.makedirs(REPORT_DIR, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if fmt.upper() == "CSV":
            path = os.path.join(REPORT_DIR, f"report_{stamp}.csv")
            with open(path, "w", encoding="utf-8", newline="") as f:
                import csv
                w = csv.writer(f)
                for line in text.splitlines():
                    if ":" in line:
                        k, _, v = line.partition(":")
                        w.writerow([k.strip(), v.strip()])
                    else:
                        w.writerow([line])
        elif fmt.upper() == "HTML":
            path = os.path.join(REPORT_DIR, f"report_{stamp}.html")
            import html as _h
            rows = []
            for line in text.splitlines():
                rows.append(f"<pre>{_h.escape(line)}</pre>")
            body = "\n".join(rows)
            html_doc = f"""<!doctype html><html><head><meta charset='utf-8'>
<title>{APP_NAME} Report</title>
<style>body{{background:#0d1117;color:#e6edf3;font-family:Consolas,monospace;
padding:20px}}pre{{margin:0;white-space:pre-wrap}}</style></head>
<body>{body}</body></html>"""
            with open(path, "w", encoding="utf-8") as f:
                f.write(html_doc)
        else:
            path = os.path.join(REPORT_DIR, f"report_{stamp}.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return path
    except Exception as e:
        return None


# ----------------------------------------------------------------------------
# WORKER THREAD
# ----------------------------------------------------------------------------
class Worker(threading.Thread):
    def __init__(self, fn, out_queue):
        super().__init__(daemon=True)
        self.fn = fn
        self.q = out_queue

    def run(self):
        try:
            self.fn(self.q)
        except TestCancelled:
            self.q.put(("cancelled", None))
        except Exception as e:
            self.q.put(("error", str(e)))


# ----------------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------------
class StorageMasterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.devices = []
        self.selected_index = None
        self.current_page = "Dashboard"
        self.msg_queue = Queue()
        self.worker = None
        self.engine = None
        self.last_report = None
        self._smart_cache = {}
        self._health_cache = None

        self.title(f"{APP_NAME}  v{APP_VERSION}")
        self.configure(bg=C_BG)
        self._setup_style()
        self._setup_window()
        self._build_layout()
        self._refresh_devices()
        self._poll_queue()
        if self.cfg.get("auto_refresh", True):
            self.after(5000, self._auto_refresh)

    # -- style / window -----------------------------------------------------
    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TCombobox", fieldbackground=C_PANEL2, background=C_PANEL2,
                        foreground=C_TEXT, arrowcolor=C_CYAN, bordercolor=C_BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", C_PANEL2)],
                  foreground=[("readonly", C_TEXT)])
        style.configure("Bar.Horizontal.TProgressbar",
                        troughcolor=C_PANEL2, background=C_CYAN,
                        lightcolor=C_CYAN, darkcolor=C_BLUE, bordercolor=C_BORDER)

    def _setup_window(self):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = 1000, 650
        if sw < 1024 or sh < 700:
            w, h = max(700, sw - 40), max(500, sh - 60)
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 3)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(820, 540)
        self.resizable(True, True)

    # -- helpers ------------------------------------------------------------
    def _btn(self, parent, text, cmd, bg=C_BLUE, fg="white", width=None, font=("Segoe UI", 9, "bold")):
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                      activebackground=C_CYAN, activeforeground="black",
                      relief="flat", bd=0, padx=10, pady=5, cursor="hand2",
                      font=font)
        if width:
            b.configure(width=width)
        return b

    def _card(self, parent, title=None):
        f = tk.Frame(parent, bg=C_PANEL, highlightthickness=1,
                     highlightbackground=C_BORDER)
        if title:
            tk.Label(f, text=title, bg=C_PANEL, fg=C_CYAN,
                     font=("Segoe UI", 10, "bold"), anchor="w").pack(
                fill="x", padx=10, pady=(8, 2))
        return f

    # -- layout -------------------------------------------------------------
    def _build_layout(self):
        # Header
        header = tk.Frame(self, bg=C_PANEL, height=52)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        tk.Label(header, text="SC-IT BOSS", bg=C_PANEL, fg=C_CYAN,
                 font=("Segoe UI", 12, "bold")).pack(side="left", padx=(14, 4))
        tk.Label(header, text="STORAGE MASTER", bg=C_PANEL, fg=C_TEXT,
                 font=("Segoe UI", 12)).pack(side="left")
        tk.Label(header, text=f"v{APP_VERSION}", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 8)).pack(side="left", padx=8)

        right = tk.Frame(header, bg=C_PANEL)
        right.pack(side="right", padx=10)
        self._btn(right, "Refresh Devices", self._refresh_devices,
                  bg=C_BLUE, font=("Segoe UI", 9, "bold")).pack(side="right")

        # Body: sidebar + content
        body = tk.Frame(self, bg=C_BG)
        body.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(body, bg=C_PANEL, width=190)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.pages_host = tk.Frame(body, bg=C_BG)
        self.pages_host.pack(side="left", fill="both", expand=True)

        self.nav_buttons = {}
        for name in ["Dashboard", "Device Information", "Fake Storage Test",
                     "Storage Health", "Speed Benchmark", "SMART Information",
                     "Capacity Analysis", "Experimental Full Test",
                     "Test Reports", "Settings", "About"]:
            b = tk.Button(self.sidebar, text="  " + name, anchor="w",
                          bg=C_PANEL, fg=C_TEXT, relief="flat", bd=0,
                          activebackground=C_PANEL2, activeforeground=C_CYAN,
                          font=("Segoe UI", 9), padx=8, pady=7,
                          command=lambda n=name: self._show_page(n))
            b.pack(fill="x", pady=1)
            self.nav_buttons[name] = b

        # Footer
        footer = tk.Frame(self, bg=C_PANEL, height=24)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer, text=f"Developed by {DEVELOPER}   |   "
                              f"{WEBSITE}   |   {GITHUB}",
                 bg=C_PANEL, fg=C_SUBTEXT, font=("Segoe UI", 8)).pack(side="left", padx=10)

        # Pages
        self.page_frames = {}
        for name in self.nav_buttons:
            f = tk.Frame(self.pages_host, bg=C_BG)
            self.page_frames[name] = f
        self._build_dashboard()
        self._build_device_info()
        self._build_fake_test()
        self._build_health()
        self._build_benchmark()
        self._build_smart()
        self._build_capacity()
        self._build_fulltest()
        self._build_reports()
        self._build_settings()
        self._build_about()

        self._show_page("Dashboard")

    def _show_page(self, name):
        self.current_page = name
        for n, f in self.page_frames.items():
            f.pack_forget()
        self.page_frames[name].pack(fill="both", expand=True)
        for n, b in self.nav_buttons.items():
            b.configure(bg=C_PANEL2 if n == name else C_PANEL,
                        fg=C_CYAN if n == name else C_TEXT)
        if name in ("Dashboard", "Device Information"):
            self._update_device_views()
        if name == "SMART Information":
            self._load_smart()
        if name == "Storage Health":
            self._load_health()
        if name == "Capacity Analysis":
            self._update_capacity_page()

    # -- device refresh -----------------------------------------------------
    def _refresh_devices(self):
        def work():
            devs = detect_devices()
            self.msg_queue.put(("devices", devs))

        threading.Thread(target=work, daemon=True).start()

    def _auto_refresh(self):
        if self.cfg.get("auto_refresh", True) and self.worker is None:
            self._refresh_devices()
        self.after(6000, self._auto_refresh)

    def _apply_devices(self, devs):
        prev_path = None
        if self.selected_index is not None and self.selected_index < len(self.devices):
            prev_path = self.devices[self.selected_index]["path"]
        self.devices = devs
        self.selected_index = None
        if prev_path:
            for i, d in enumerate(devs):
                if d["path"] == prev_path:
                    self.selected_index = i
                    break
        if self.selected_index is None and devs:
            self.selected_index = 0

        items = []
        for d in devs:
            items.append(f"{d['drive_letter']}  -  {d['model']}  "
                         f"({human_bytes(d['size'])}, {d['device_type']})")
        for combo in (getattr(self, "dev_combo", None),
                      getattr(self, "fake_dev_combo", None),
                      getattr(self, "bench_dev_combo", None)):
            if combo is not None:
                combo["values"] = items
                if items and combo.get() not in items:
                    combo.current(0 if self.selected_index is None else self.selected_index)
        self._update_device_views()

    def _selected_device(self):
        if self.selected_index is None or self.selected_index >= len(self.devices):
            return None
        return self.devices[self.selected_index]

    # -- shared device selection widgets -----------------------------------
    def _device_selector(self, parent, attr_name):
        row = tk.Frame(parent, bg=C_BG)
        row.pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(row, text="Device:", bg=C_BG, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        combo = ttk.Combobox(row, state="readonly", width=70)
        combo.pack(side="left", padx=8, fill="x", expand=True)
        combo.bind("<<ComboboxSelected>>", lambda e: self._on_combo_select(attr_name))
        setattr(self, attr_name + "_combo", combo)
        return combo

    def _on_combo_select(self, attr_name):
        combo = getattr(self, attr_name + "_combo")
        idx = combo.current()
        if idx >= 0 and idx < len(self.devices):
            self.selected_index = idx
            self._update_device_views()
        self._on_device_changed(attr_name)

    def _on_device_changed(self, attr_name):
        if attr_name in ("dev", "fake_dev", "bench_dev"):
            self._update_device_views()

    # ---------------------------------------------------------------------
    # DASHBOARD
    # ---------------------------------------------------------------------
    def _build_dashboard(self):
        page = self.page_frames["Dashboard"]
        tk.Label(page, text="Dashboard", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        sel = self._card(page)
        sel.pack(fill="x", padx=12, pady=6)
        inner = tk.Frame(sel, bg=C_PANEL)
        inner.pack(fill="x", padx=10, pady=8)
        tk.Label(inner, text="Selected Device:", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        self.dev_combo = ttk.Combobox(inner, state="readonly", width=70)
        self.dev_combo.pack(side="left", padx=8, fill="x", expand=True)
        self.dev_combo.bind("<<ComboboxSelected>>",
                            lambda e: self._on_combo_select("dev"))

        cards = tk.Frame(page, bg=C_BG)
        cards.pack(fill="both", expand=True, padx=12, pady=6)
        self.dash_vars = {}
        specs = [
            ("Model", "model"), ("Brand", "brand"), ("Serial", "serial"),
            ("Firmware", "firmware"), ("Capacity", "size"),
            ("Free Space", "free"), ("File System", "filesystem"),
            ("Device Type", "device_type"),
        ]
        for i, (label, key) in enumerate(specs):
            r, c = divmod(i, 4)
            card = self._card(cards)
            card.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")
            tk.Label(card, text=label, bg=C_PANEL, fg=C_SUBTEXT,
                     font=("Segoe UI", 8)).pack(anchor="w", padx=8, pady=(6, 0))
            var = tk.StringVar(value="--")
            tk.Label(card, textvariable=var, bg=C_PANEL, fg=C_CYAN,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=(0, 6))
            self.dash_vars[key] = var
        for c in range(4):
            cards.columnconfigure(c, weight=1)

        self.dash_status = tk.Label(page, text="Ready.", bg=C_BG, fg=C_SUBTEXT,
                                    font=("Segoe UI", 9), anchor="w")
        self.dash_status.pack(fill="x", padx=14, pady=4)

    def _update_device_views(self):
        dev = self._selected_device()
        if dev is None:
            for var in self.dash_vars.values():
                var.set("--")
            return
        mapping = {
            "model": dev["model"],
            "brand": dev["brand"],
            "serial": dev["serial"],
            "firmware": dev["firmware"],
            "size": human_bytes(dev["size"]),
            "free": human_bytes(dev["free"]),
            "filesystem": dev["filesystem"],
            "device_type": dev["device_type"],
        }
        for k, v in mapping.items():
            if k in self.dash_vars:
                self.dash_vars[k].set(str(v))

        # Sync combos
        for attr in ("dev", "fake_dev", "bench_dev"):
            combo = getattr(self, attr + "_combo", None)
            if combo is not None and self.selected_index is not None:
                if 0 <= self.selected_index < len(combo["values"]):
                    combo.current(self.selected_index)

        # Device information page
        if hasattr(self, "info_labels"):
            self._update_device_info_page(dev)

    # ---------------------------------------------------------------------
    # DEVICE INFORMATION
    # ---------------------------------------------------------------------
    def _build_device_info(self):
        page = self.page_frames["Device Information"]
        tk.Label(page, text="Device Information", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        container = tk.Frame(page, bg=C_BG)
        container.pack(fill="both", expand=True, padx=12, pady=6)

        self.info_labels = {}
        fields = [
            ("Device Name", "volume_name"), ("Manufacturer", "manufacturer"),
            ("Product Brand", "brand"), ("Model Number", "model"),
            ("Serial Number", "serial"), ("Firmware Version", "firmware"),
            ("Device Type", "device_type"), ("Physical Disk", "disk_index"),
            ("Drive Letter", "drive_letter"), ("Total Capacity", "size"),
            ("Used Capacity", "used"), ("Free Capacity", "free"),
            ("File System", "filesystem"), ("Partitions", "partitions"),
            ("Logical Sector Size", "sector_size"),
            ("Physical Sector Size", "sector_size"),
            ("Connection Interface", "interface"), ("USB / Device ID", "pnp"),
        ]
        for i, (label, key) in enumerate(fields):
            col = (i % 2)
            r = i // 2
            cell = tk.Frame(container, bg=C_PANEL)
            cell.grid(row=r, column=col, sticky="nsew", padx=4, pady=2)
            tk.Label(cell, text=label, bg=C_PANEL, fg=C_SUBTEXT,
                     width=18, anchor="w", font=("Segoe UI", 8)).pack(side="left", padx=6)
            var = tk.StringVar(value="--")
            tk.Label(cell, textvariable=var, bg=C_PANEL, fg=C_TEXT,
                     anchor="w", font=("Segoe UI", 9)).pack(side="left", fill="x",
                                                          expand=True, padx=4)
            self.info_labels[key] = var
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)

    def _update_device_info_page(self, dev):
        for key, var in self.info_labels.items():
            v = dev.get(key)
            if key in ("size", "used", "free"):
                var.set(human_bytes(v))
            elif v is None or v == "":
                var.set("Not Available")
            else:
                var.set(str(v))

    # ---------------------------------------------------------------------
    # FAKE STORAGE TEST
    # ---------------------------------------------------------------------
    def _build_fake_test(self):
        page = self.page_frames["Fake Storage Test"]
        tk.Label(page, text="Fake Storage Test", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        sel = tk.Frame(page, bg=C_BG)
        sel.pack(fill="x", padx=12)
        tk.Label(sel, text="Device:", bg=C_BG, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        self.fake_dev_combo = ttk.Combobox(sel, state="readonly", width=68)
        self.fake_dev_combo.pack(side="left", padx=6, fill="x", expand=True)
        self.fake_dev_combo.bind("<<ComboboxSelected>>",
                                 lambda e: self._on_combo_select("fake_dev"))

        opt = self._card(page)
        opt.pack(fill="x", padx=12, pady=6)
        inner = tk.Frame(opt, bg=C_PANEL)
        inner.pack(fill="x", padx=10, pady=6)

        tk.Label(inner, text="Test Mode:", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w")
        self.test_mode_var = tk.StringVar(value="quick")
        for i, (val, lbl) in enumerate([("quick", "Quick (default)"),
                                        ("advanced", "Advanced (max safe)")]):
            tk.Radiobutton(inner, text=lbl, variable=self.test_mode_var, value=val,
                           bg=C_PANEL, fg=C_TEXT, selectcolor=C_PANEL2,
                           activebackground=C_PANEL, activeforeground=C_CYAN,
                           font=("Segoe UI", 9)).grid(row=0, column=1 + i, sticky="w", padx=6)

        tk.Label(inner, text="Test Size:", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.test_size_var = tk.StringVar(value=self.cfg.get("default_test_size", "512MB"))
        size_values = ["100MB", "256MB", "512MB", "1GB", "2GB", "4GB", "Custom"]
        self.test_size_combo = ttk.Combobox(inner, state="readonly", width=12,
                                            values=size_values, textvariable=self.test_size_var)
        self.test_size_combo.grid(row=1, column=1, sticky="w", padx=6, pady=(6, 0))
        self.test_size_combo.bind("<<ComboboxSelected>>", self._on_test_size_change)
        self.custom_size_entry = tk.Entry(inner, bg=C_PANEL2, fg=C_TEXT,
                                          insertbackground=C_TEXT, width=10,
                                          relief="flat", font=("Segoe UI", 9))
        self.custom_size_entry.grid(row=1, column=2, sticky="w", padx=6, pady=(6, 0))
        self.custom_size_entry.insert(0, "e.g. 750MB")
        self.custom_size_entry.configure(state="disabled")

        self.start_btn = self._btn(inner, "Start Test", self._start_fake_test,
                                   bg=C_BLUE)
        self.start_btn.grid(row=1, column=3, padx=10, pady=(6, 0))
        self.cancel_btn = self._btn(inner, "Cancel", self._cancel_test,
                                    bg=C_RED)
        self.cancel_btn.grid(row=1, column=4, padx=4, pady=(6, 0))
        self.cancel_btn.configure(state="disabled")

        self.progress = ttk.Progressbar(page, style="Bar.Horizontal.TProgressbar",
                                        maximum=100, mode="determinate")
        self.progress.pack(fill="x", padx=14, pady=(4, 2))
        self.status_var = tk.StringVar(value="Idle.")
        tk.Label(page, textvariable=self.status_var, bg=C_BG, fg=C_SUBTEXT,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14)

        result_card = self._card(page, "Results")
        result_card.pack(fill="both", expand=True, padx=12, pady=6)
        self.result_text = tk.Text(result_card, bg=C_PANEL, fg=C_TEXT,
                                   insertbackground=C_TEXT, relief="flat",
                                   font=("Consolas", 9), wrap="word", height=10)
        self.result_text.pack(fill="both", expand=True, padx=8, pady=6)

        warn = tk.Label(page, bg=C_BG, fg=C_YELLOW, font=("Segoe UI", 8),
                        text=("Safe mode: only uses free space and application-owned "
                              "temp files. Existing user data is never touched."))
        warn.pack(fill="x", padx=14, pady=2)

    def _on_test_size_change(self, event=None):
        if self.test_size_var.get() == "Custom":
            self.custom_size_entry.configure(state="normal")
        else:
            self.custom_size_entry.configure(state="disabled")

    def _resolve_test_size(self):
        val = self.test_size_var.get()
        if val == "Custom":
            b = parse_size_to_bytes(self.custom_size_entry.get())
            if not b or b <= 0:
                messagebox.showerror("Invalid size", "Enter a size such as 750MB.")
                return None
            return b
        return parse_size_to_bytes(val)

    def _start_fake_test(self):
        dev = self._selected_device()
        if dev is None:
            messagebox.showerror("No device", "Select a device first.")
            return
        if not os.path.exists(dev["path"]):
            messagebox.showerror("Device unavailable",
                                 "Drive is not accessible.")
            return

        size = self._resolve_test_size()
        if size is None:
            return
        safety = int(self.cfg.get("safety_margin_mb", 128)) * 1024 * 1024
        free = dev["free"]
        if self.test_mode_var.get() == "advanced":
            size = max(0, free - safety)
            if size < 32 * 1024 * 1024:
                messagebox.showerror(
                    "Insufficient free space",
                    "Not enough free space for an advanced test "
                    "(safety margin is too large). Reduce the safety margin "
                    "in Settings.")
                return
        else:
            if size > free - 16 * 1024 * 1024:
                messagebox.showerror(
                    "Insufficient free space",
                    f"Requested {human_bytes(size)} but only "
                    f"{human_bytes(free)} free. Choose a smaller size.")
                return

        block = int(self.cfg.get("block_size_mb", 1)) * 1024 * 1024
        buffer = int(self.cfg.get("read_buffer_mb", 1)) * 1024 * 1024
        self.result_text.delete("1.0", "end")
        self._append_result(f"Device : {dev['drive_letter']} {dev['model']}\n")
        self._append_result(f"Size   : {human_bytes(size)} "
                            f"(reported capacity {human_bytes(dev['size'])})\n")
        self._append_result(f"Mode   : {self.test_mode_var.get()}\n\n")

        self.engine = TestEngine(dev, block_size=block, buffer_size=buffer,
                                 log=lambda m, t="info": self._append_result(
                                     f"[{now_str()}] {m}\n"))
        self.cancel_btn.configure(state="normal")
        self.start_btn.configure(state="disabled")
        self.progress["value"] = 0

        def work(q):
            eng = self.engine
            q.put(("status", "Writing test data..."))
            files = eng.write_test_data(
                size,
                progress_cb=lambda w, t: q.put(("progress", (w, t, "Writing")))
            )
            if not files:
                q.put(("status", "Write stage produced no files."))
                q.put(("done", eng))
                return
            q.put(("status", "Verifying (read + SHA-256)..."))
            eng.verify_test_data(
                progress_cb=lambda i, t: q.put(("progress", (i, t, "Verifying")))
            )
            q.put(("done", eng))

        self.worker = Worker(work, self.msg_queue)
        self.worker.start()

    def _cancel_test(self):
        if self.engine:
            self.engine.cancel_event.set()
            self.status_var.set("Cancelling...")

    def _append_result(self, text):
        self.result_text.insert("end", text)
        self.result_text.see("end")

    # ---------------------------------------------------------------------
    # STORAGE HEALTH
    # ---------------------------------------------------------------------
    def _build_health(self):
        page = self.page_frames["Storage Health"]
        tk.Label(page, text="Storage Health", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))
        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        self.health_text = tk.Text(card, bg=C_PANEL, fg=C_TEXT,
                                   insertbackground=C_TEXT, relief="flat",
                                   font=("Consolas", 10), wrap="word")
        self.health_text.pack(fill="both", expand=True, padx=8, pady=6)
        self._btn(page, "Reload Health", self._load_health, bg=C_BLUE).pack(
            anchor="e", padx=14, pady=4)

    def _load_health(self):
        dev = self._selected_device()
        if dev is None:
            return
        self.health_text.delete("1.0", "end")

        def work():
            smart = get_smart_info(dev)
            self.msg_queue.put(("health", (dev, smart)))

        threading.Thread(target=work, daemon=True).start()

    def _apply_health(self, payload):
        dev, smart = payload
        health = health_assessment(smart)
        self.health_text.delete("1.0", "end")
        self.health_text.insert("end", f"Device: {dev['model']}\n")
        self.health_text.insert("end", f"Type  : {dev['device_type']}\n\n")
        self.health_text.insert("end", f"Assessment: {health[0]}\n")
        self.health_text.insert("end", health[2] + "\n\n")
        if smart["available"]:
            self.health_text.insert("end", "Source: " + smart["source"] + "\n\n")
            for k, v in smart["values"].items():
                self.health_text.insert("end", f"{k:<22}: {v}\n")
        else:
            self.health_text.insert("end", "SMART Not Available.\n")
            self.health_text.insert("end", smart.get("message", "") + "\n")

    # ---------------------------------------------------------------------
    # SPEED BENCHMARK
    # ---------------------------------------------------------------------
    def _build_benchmark(self):
        page = self.page_frames["Speed Benchmark"]
        tk.Label(page, text="Speed Benchmark", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        sel = tk.Frame(page, bg=C_BG)
        sel.pack(fill="x", padx=12)
        tk.Label(sel, text="Device:", bg=C_BG, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        self.bench_dev_combo = ttk.Combobox(sel, state="readonly", width=68)
        self.bench_dev_combo.pack(side="left", padx=6, fill="x", expand=True)
        self.bench_dev_combo.bind("<<ComboboxSelected>>",
                                  lambda e: self._on_combo_select("bench_dev"))

        opts = self._card(page)
        opts.pack(fill="x", padx=12, pady=6)
        inner = tk.Frame(opts, bg=C_PANEL)
        inner.pack(fill="x", padx=10, pady=6)
        tk.Label(inner, text="Test Size:", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w")
        self.bench_size_var = tk.StringVar(value="500MB")
        ttk.Combobox(inner, state="readonly", width=10,
                     values=["100MB", "500MB", "1GB", "2GB"],
                     textvariable=self.bench_size_var).grid(row=0, column=1, padx=6)
        self._btn(inner, "Run Benchmark", self._run_benchmark,
                  bg=C_BLUE).grid(row=0, column=2, padx=8)

        self.bench_progress = ttk.Progressbar(page,
                                              style="Bar.Horizontal.TProgressbar",
                                              maximum=100)
        self.bench_progress.pack(fill="x", padx=14, pady=4)

        self.bench_status = tk.StringVar(value="Idle.")
        tk.Label(page, textvariable=self.bench_status, bg=C_BG, fg=C_SUBTEXT,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14)

        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        self.bench_text = tk.Text(card, bg=C_PANEL, fg=C_TEXT,
                                  insertbackground=C_TEXT, relief="flat",
                                  font=("Consolas", 10), wrap="word")
        self.bench_text.pack(fill="both", expand=True, padx=8, pady=6)

    def _run_benchmark(self):
        dev = self._selected_device()
        if dev is None:
            messagebox.showerror("No device", "Select a device.")
            return
        size = parse_size_to_bytes(self.bench_size_var.get()) or 500 * 1000 * 1000
        if size > dev["free"] - 16 * 1024 * 1024:
            messagebox.showerror("Insufficient space",
                                 "Benchmark size exceeds free space.")
            return
        self.bench_text.delete("1.0", "end")
        self.bench_status.set("Running benchmark...")

        block = 1 << 20

        def work(q):
            eng = TestEngine(dev, block_size=block, buffer_size=1 << 20,
                             log=lambda m, t="info": None)
            t0 = time.time()
            files = eng.write_test_data(
                size,
                progress_cb=lambda w, t: q.put(("bench_progress",
                                                (w, t, "Write")))
            )
            wt = time.time() - t0
            read_bytes = 0
            t1 = time.time()
            eng.verify_test_data(
                progress_cb=lambda i, t: q.put(("bench_progress",
                                                (i, t, "Read")))
            )
            rt = time.time() - t1
            ws = (eng.stats["written"] / wt) if wt > 0 else 0
            rs = (eng.stats["read"] / rt) if rt > 0 else 0
            q.put(("bench_done", {
                "written": eng.stats["written"],
                "read": eng.stats["read"],
                "write_speed": ws,
                "read_speed": rs,
                "wt": wt, "rt": rt,
                "verified": eng.stats["verified"],
                "engine": eng,
            }))

        self.worker = Worker(work, self.msg_queue)
        self.worker.start()

    def _apply_bench(self, data):
        self.bench_text.delete("1.0", "end")
        self.bench_text.insert("end", f"Tested size   : {human_bytes(data['written'])}\n")
        self.bench_text.insert("end", f"Write time    : {data['wt']:.2f} s\n")
        self.bench_text.insert("end", f"Read time     : {data['rt']:.2f} s\n")
        self.bench_text.insert("end",
                               f"Write speed   : {human_bytes(data['write_speed'])}/s\n")
        self.bench_text.insert("end",
                               f"Read speed    : {human_bytes(data['read_speed'])}/s\n")
        self.bench_text.insert("end",
                               f"Verified      : {human_bytes(data['verified'])}\n")
        self.bench_status.set("Benchmark complete.")
        try:
            data["engine"].cleanup()
        except Exception:
            pass

    # ---------------------------------------------------------------------
    # SMART INFORMATION
    # ---------------------------------------------------------------------
    def _build_smart(self):
        page = self.page_frames["SMART Information"]
        tk.Label(page, text="SMART Information", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))
        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        self.smart_text = tk.Text(card, bg=C_PANEL, fg=C_TEXT,
                                  insertbackground=C_TEXT, relief="flat",
                                  font=("Consolas", 10), wrap="word")
        self.smart_text.pack(fill="both", expand=True, padx=8, pady=6)
        self._btn(page, "Reload SMART", self._load_smart, bg=C_BLUE).pack(
            anchor="e", padx=14, pady=4)

    def _load_smart(self):
        dev = self._selected_device()
        if dev is None:
            return
        self.smart_text.delete("1.0", "end")
        self.smart_text.insert("end", "Loading SMART data...\n")

        def work():
            smart = get_smart_info(dev)
            self.msg_queue.put(("smart", (dev, smart)))

        threading.Thread(target=work, daemon=True).start()

    def _apply_smart(self, payload):
        dev, smart = payload
        self.smart_text.delete("1.0", "end")
        self.smart_text.insert("end", f"Device : {dev['model']}\n")
        self.smart_text.insert("end", f"Type   : {dev['device_type']}\n")
        self.smart_text.insert("end", f"Serial : {dev['serial']}\n\n")
        if smart["available"]:
            self.smart_text.insert("end", "Source: " + smart["source"] + "\n\n")
            for k, v in smart["values"].items():
                self.smart_text.insert("end", f"{k:<24}: {v}\n")
        else:
            self.smart_text.insert("end",
                                   "SMART NOT AVAILABLE for this device.\n\n")
            self.smart_text.insert("end", smart.get("message", "") + "\n")
            self.smart_text.insert(
                "end",
                "\nNote: Many USB flash drives / card readers do not pass SMART "
                "data through their bridge chip. That does not imply the device "
                "is faulty.\n")

    # ---------------------------------------------------------------------
    # CAPACITY ANALYSIS
    # ---------------------------------------------------------------------
    def _build_capacity(self):
        page = self.page_frames["Capacity Analysis"]
        tk.Label(page, text="Capacity Analysis", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        conv = self._card(page, "Capacity Converter")
        conv.pack(fill="x", padx=12, pady=6)
        row = tk.Frame(conv, bg=C_PANEL)
        row.pack(fill="x", padx=10, pady=8)
        tk.Label(row, text="Bytes / Size:", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        self.cap_entry = tk.Entry(row, bg=C_PANEL2, fg=C_TEXT,
                                  insertbackground=C_TEXT, width=20, relief="flat",
                                  font=("Segoe UI", 10))
        self.cap_entry.pack(side="left", padx=8)
        self.cap_entry.insert(0, "128000000000")
        self._btn(row, "Convert", self._do_capacity, bg=C_BLUE).pack(side="left")
        self._btn(row, "Use Selected Device", self._cap_use_device,
                  bg=C_PANEL2).pack(side="left", padx=6)

        self.cap_text = tk.Text(page, bg=C_PANEL, fg=C_TEXT,
                                insertbackground=C_TEXT, relief="flat",
                                font=("Consolas", 10), wrap="word")
        self.cap_text.pack(fill="both", expand=True, padx=12, pady=6)

    def _cap_use_device(self):
        dev = self._selected_device()
        if dev:
            self.cap_entry.delete(0, "end")
            self.cap_entry.insert(0, str(dev["size"]))
            self._do_capacity()

    def _do_capacity(self):
        txt = self.cap_entry.get().strip()
        if txt.lower().endswith("b") or any(txt.upper().endswith(s)
                                            for s in ("KB", "MB", "GB", "TB")):
            n = parse_size_to_bytes(txt)
        else:
            try:
                n = int(float(txt))
            except Exception:
                n = None
        if not n:
            messagebox.showerror("Invalid input", "Enter a number of bytes or a size.")
            return
        self.cap_text.delete("1.0", "end")
        self.cap_text.insert("end", f"Input bytes: {n:,}\n\n")
        self.cap_text.insert("end", "Decimal (SI):\n")
        for u, d in [("KB", 1000), ("MB", 1000**2), ("GB", 1000**3), ("TB", 1000**4)]:
            self.cap_text.insert("end", f"  {u:<4}: {n/d:,.4f}\n")
        self.cap_text.insert("end", "\nBinary (IEC):\n")
        for u, d in [("KiB", 1024), ("MiB", 1024**2), ("GiB", 1024**3), ("TiB", 1024**4)]:
            self.cap_text.insert("end", f"  {u:<4}: {n/d:,.4f}\n")
        self.cap_text.insert(
            "end",
            "\nNote: advertised decimal GB vs Windows-reported binary GiB is "
            "normal. A 128 GB drive showing ~119 GiB in Windows is NOT fake.\n")

    def _update_capacity_page(self):
        pass

    # ---------------------------------------------------------------------
    # EXPERIMENTAL FULL TEST
    # ---------------------------------------------------------------------
    def _build_fulltest(self):
        page = self.page_frames["Experimental Full Test"]
        tk.Label(page, text="Experimental Full Capacity Test", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        warn = tk.Label(page, bg="#3a1414", fg=C_RED, justify="left",
                        font=("Segoe UI", 9, "bold"), padx=10, pady=8,
                        text=("FULL CAPACITY TEST MAY DESTROY EXISTING DATA.\n"
                              "BACK UP YOUR DATA BEFORE CONTINUING."))
        warn.pack(fill="x", padx=12, pady=6)

        info = tk.Label(page, bg=C_BG, fg=C_SUBTEXT, justify="left",
                        font=("Segoe UI", 9), wraplength=920,
                        text=(
                            "A complete physical-capacity verification requires "
                            "testing every addressable sector, including the area "
                            "Windows currently reports as occupied. This module is "
                            "therefore disabled by default and requires explicit "
                            "confirmation.\n\n"
                            "This build intentionally refuses to perform any "
                            "destructive operation. If a full physical test cannot "
                            "be guaranteed without overwriting existing data, the "
                            "software will not proceed.\n\n"
                            "For safety you may still run the Advanced Capacity "
                            "Test from the Fake Storage Test page - it verifies "
                            "only free space and never touches user data."))
        info.pack(fill="x", padx=14, pady=4)

        box = self._card(page)
        box.pack(fill="both", expand=True, padx=12, pady=6)
        inner = tk.Frame(box, bg=C_PANEL)
        inner.pack(fill="x", padx=10, pady=10)

        tk.Label(inner, text="This experimental module is disabled.", bg=C_PANEL,
                 fg=C_YELLOW, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.full_confirm_entry = tk.Entry(inner, bg=C_PANEL2, fg=C_TEXT,
                                           insertbackground=C_TEXT, width=40,
                                           relief="flat", font=("Segoe UI", 9))
        self.full_confirm_entry.pack(anchor="w", pady=6)
        self._btn(inner, "Request Full Test (requires admin)", self._full_test_denied,
                  bg=C_RED).pack(anchor="w")

    def _full_test_denied(self):
        messagebox.showwarning(
            "Full Test Disabled",
            "The experimental full capacity test is disabled because it cannot "
            "be guaranteed to preserve existing user data on this system.\n\n"
            "Use the Advanced Capacity Test on the Fake Storage Test page to "
            "safely verify all free space.")


    # ---------------------------------------------------------------------
    # TEST REPORTS
    # ---------------------------------------------------------------------
    def _build_reports(self):
        page = self.page_frames["Test Reports"]
        tk.Label(page, text="Test Reports", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        btns = tk.Frame(page, bg=C_BG)
        btns.pack(fill="x", padx=12, pady=4)
        self._btn(btns, "Generate Report", self._gen_report, bg=C_BLUE).pack(side="left")
        self._btn(btns, "Save TXT", lambda: self._save_report("TXT"),
                  bg=C_PANEL2).pack(side="left", padx=4)
        self._btn(btns, "Save CSV", lambda: self._save_report("CSV"),
                  bg=C_PANEL2).pack(side="left", padx=4)
        self._btn(btns, "Save HTML", lambda: self._save_report("HTML"),
                  bg=C_PANEL2).pack(side="left", padx=4)
        self._btn(btns, "Copy", self._copy_report, bg=C_PANEL2).pack(side="left", padx=4)
        self._btn(btns, "Open Folder", self._open_report_folder,
                  bg=C_PANEL2).pack(side="left", padx=4)

        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        self.report_text = tk.Text(card, bg=C_PANEL, fg=C_TEXT,
                                   insertbackground=C_TEXT, relief="flat",
                                   font=("Consolas", 9), wrap="word")
        self.report_text.pack(fill="both", expand=True, padx=8, pady=6)

    def _gen_report(self):
        dev = self._selected_device()
        if dev is None:
            messagebox.showerror("No device", "Select a device first.")
            return
        smart = get_smart_info(dev)
        health = health_assessment(smart)
        stats = None
        fake = None
        if self.engine is not None and self.engine.stats["written"] > 0:
            stats = dict(self.engine.stats)
            fake = estimate_fake_status(dev["size"], stats["written"],
                                        stats["verified"])
        text = build_report(dev, smart, health, stats, fake)
        self.report_text.delete("1.0", "end")
        self.report_text.insert("end", text)
        self.last_report = text
        if self.cfg.get("auto_save_reports"):
            save_report(text, "TXT")

    def _save_report(self, fmt):
        text = self.report_text.get("1.0", "end").strip()
        if not text:
            self._gen_report()
            text = self.report_text.get("1.0", "end").strip()
        if not text:
            return
        path = save_report(text, fmt)
        if path:
            messagebox.showinfo("Report saved", path)
            self._open_report_folder()
        else:
            messagebox.showerror("Save failed",
                                 "Could not write the report file.")

    def _copy_report(self):
        text = self.report_text.get("1.0", "end").strip()
        if not text:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            messagebox.showinfo("Copied", "Report copied to clipboard.")
        except Exception:
            pass

    def _open_report_folder(self):
        os.makedirs(REPORT_DIR, exist_ok=True)
        try:
            if IS_WINDOWS:
                os.startfile(REPORT_DIR)  # noqa
            else:
                subprocess.Popen(["xdg-open", REPORT_DIR])
        except Exception:
            messagebox.showinfo("Report folder", REPORT_DIR)

    # ---------------------------------------------------------------------
    # SETTINGS
    # ---------------------------------------------------------------------
    def _build_settings(self):
        page = self.page_frames["Settings"]
        tk.Label(page, text="Settings", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        inner = tk.Frame(card, bg=C_PANEL)
        inner.pack(fill="x", padx=12, pady=10)

        self.set_vars = {}
        def row(label, key, widget_type="entry", values=None):
            r = tk.Frame(inner, bg=C_PANEL)
            r.pack(fill="x", pady=3)
            tk.Label(r, text=label, bg=C_PANEL, fg=C_SUBTEXT, width=26,
                     anchor="w", font=("Segoe UI", 9)).pack(side="left")
            var = tk.StringVar(value=str(self.cfg.get(key, "")))
            if widget_type == "combo":
                w = ttk.Combobox(r, state="readonly", values=values,
                                 textvariable=var, width=20)
            else:
                w = tk.Entry(r, bg=C_PANEL2, fg=C_TEXT, insertbackground=C_TEXT,
                             textvariable=var, width=32, relief="flat",
                             font=("Segoe UI", 9))
            w.pack(side="left")
            self.set_vars[key] = var

        row("Default Test Size", "default_test_size", "combo",
            ["100MB", "256MB", "512MB", "1GB", "2GB", "4GB"])
        row("Block Size (MB)", "block_size_mb")
        row("Read Buffer (MB)", "read_buffer_mb")
        row("Free Space Safety Margin (MB)", "safety_margin_mb")
        row("Temporary Test File Location", "temp_location")
        row("Speed Display Unit", "speed_unit", "combo", ["MB/s", "GB/s"])
        row("Auto Refresh Devices (true/false)", "auto_refresh")
        row("Auto Save Reports (true/false)", "auto_save_reports")

        self._btn(inner, "Save Settings", self._save_settings,
                  bg=C_BLUE).pack(anchor="w", pady=10)

    def _save_settings(self):
        def to_bool(v):
            return str(v).strip().lower() in ("1", "true", "yes", "on")
        self.cfg["default_test_size"] = self.set_vars["default_test_size"].get()
        try:
            self.cfg["block_size_mb"] = max(1, int(float(
                self.set_vars["block_size_mb"].get())))
        except Exception:
            pass
        try:
            self.cfg["read_buffer_mb"] = max(1, int(float(
                self.set_vars["read_buffer_mb"].get())))
        except Exception:
            pass
        try:
            self.cfg["safety_margin_mb"] = max(0, int(float(
                self.set_vars["safety_margin_mb"].get())))
        except Exception:
            pass
        self.cfg["temp_location"] = self.set_vars["temp_location"].get()
        self.cfg["speed_unit"] = self.set_vars["speed_unit"].get()
        self.cfg["auto_refresh"] = to_bool(self.set_vars["auto_refresh"].get())
        self.cfg["auto_save_reports"] = to_bool(
            self.set_vars["auto_save_reports"].get())
        save_config(self.cfg)
        messagebox.showinfo("Settings saved", "Settings saved to " + CONFIG_PATH)

    # ---------------------------------------------------------------------
    # ABOUT
    # ---------------------------------------------------------------------
    def _build_about(self):
        page = self.page_frames["About"]
        tk.Label(page, text="About", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(10, 4))
        card = self._card(page)
        card.pack(fill="both", expand=True, padx=12, pady=6)
        inner = tk.Frame(card, bg=C_PANEL)
        inner.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(inner, text=APP_NAME, bg=C_PANEL, fg=C_CYAN,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(inner, text="Professional USB, SD Card, SSD & HDD "
                             "Diagnostic Tool.",
                 bg=C_PANEL, fg=C_TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 10))
        tk.Label(inner, text="Developed by " + DEVELOPER, bg=C_PANEL, fg=C_TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))

        for label, url in [("Website", WEBSITE), ("SoftKey Bazar", SOFTKEY),
                           ("GitHub", GITHUB)]:
            r = tk.Frame(inner, bg=C_PANEL)
            r.pack(fill="x", pady=2)
            tk.Label(r, text=label + ":", bg=C_PANEL, fg=C_SUBTEXT, width=14,
                     anchor="w", font=("Segoe UI", 9)).pack(side="left")
            link = tk.Label(r, text=url, bg=C_PANEL, fg=C_CYAN,
                            font=("Segoe UI", 9, "underline"), cursor="hand2")
            link.pack(side="left")
            link.bind("<Button-1>", lambda e, u=url: open_url(u))

        tk.Label(inner, text=f"\nVersion: {APP_VERSION}", bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor="w")
        tk.Label(inner,
                 text="\nAll links open in a new browser tab.",
                 bg=C_PANEL, fg=C_SUBTEXT,
                 font=("Segoe UI", 8, "italic")).pack(anchor="w")

    # ---------------------------------------------------------------------
    # MESSAGE QUEUE POLLING
    # ---------------------------------------------------------------------
    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.msg_queue.get_nowait()
                self._handle_message(kind, payload)
        except Empty:
            pass
        self.after(120, self._poll_queue)

    def _handle_message(self, kind, payload):
        if kind == "devices":
            self._apply_devices(payload)
        elif kind == "status":
            self.status_var.set(payload)
        elif kind == "progress":
            done, total, phase = payload
            if total > 0:
                pct = min(100, done / total * 100)
                self.progress["value"] = pct
            self.status_var.set(f"{phase}: {done} / {total}")
        elif kind == "bench_progress":
            done, total, phase = payload
            if total > 0:
                self.bench_progress["value"] = min(100, done / total * 100)
            self.bench_status.set(f"{phase}: {done} / {total}")
        elif kind == "done":
            eng = payload
            if isinstance(eng, TestEngine):
                self._finish_fake_test(eng)
            self.start_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")
            self.worker = None
        elif kind == "bench_done":
            self._apply_bench(payload)
            self.worker = None
        elif kind == "smart":
            self._apply_smart(payload)
        elif kind == "health":
            self._apply_health(payload)
        elif kind == "cancelled":
            self.status_var.set("Cancelled.")
            self.start_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")
            self.worker = None
            if self.engine:
                try:
                    self.engine.save_manifest()
                except Exception:
                    pass
        elif kind == "error":
            self.status_var.set(f"Error: {payload}")
            self.start_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")
            self.worker = None

    def _finish_fake_test(self, eng):
        dev = self._selected_device()
        s = eng.stats
        self._append_result("\n--- TEST SUMMARY ---\n")
        self._append_result(f"Written      : {human_bytes(s['written'])}\n")
        self._append_result(f"Read         : {human_bytes(s['read'])}\n")
        self._append_result(f"Verified     : {human_bytes(s['verified'])}\n")
        self._append_result(f"Failed       : {human_bytes(s['failed'])}\n")
        self._append_result(f"Corrupted    : {s['corrupted_blocks']}\n")
        self._append_result(f"Missing      : {s['missing_blocks']}\n")
        if s["write_seconds"] > 0:
            self._append_result(
                f"Write speed  : {human_bytes(s['written']/s['write_seconds'])}/s\n")
        if s["read_seconds"] > 0:
            self._append_result(
                f"Read speed   : {human_bytes(s['read']/s['read_seconds'])}/s\n")
        if s["errors"]:
            self._append_result(f"Errors       : {len(s['errors'])}\n")
            for e in s["errors"][:8]:
                self._append_result("  " + e + "\n")

        if dev:
            fake = estimate_fake_status(dev["size"], s["written"], s["verified"])
            self._append_result(f"\nAssessment : {fake[0]}\n{fake[2]}\n")

        self.status_var.set("Test complete.")
        self.progress["value"] = 100
        # Cleanup on success only
        if s["failed"] == 0 and s["corrupted_blocks"] == 0 and s["missing_blocks"] == 0:
            removed = eng.cleanup()
            self._append_result(f"\nCleanup: removed {removed} test files.\n")
        else:
            self._append_result(
                "\nCleanup skipped because failures were detected.\n"
                "Failed test files are preserved for evidence.\n"
                "You may remove them manually from: "
                f"{eng.test_dir}\n")

    # ---------------------------------------------------------------------
    # CLEAN SHUTDOWN
    # ---------------------------------------------------------------------
    def destroy(self):
        if self.engine and self.worker and self.worker.is_alive():
            self.engine.cancel_event.set()
        super().destroy()


# ----------------------------------------------------------------------------
# ENTRY
# ----------------------------------------------------------------------------
def main():
    try:
        app = StorageMasterApp()
        app.mainloop()
    except Exception as e:
        try:
            messagebox.showerror("Fatal error", str(e))
        except Exception:
            print("Fatal error:", e)


if __name__ == "__main__":
    main()
