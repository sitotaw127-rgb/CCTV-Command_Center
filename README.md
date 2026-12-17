This application is a CCTV Network Command Center (Telegram Alerts)—a Python desktop tool built to monitor Hikvision NVR camera channels in real time via ISAPI and send instant notifications when cameras go offline.

Key Features

* Real-Time NVR Channel Monitoring: Connects to Hikvision NVRs via HTTP Digest Authentication (`/ISAPI/ContentMgmt/InputProxy/channels/status`) to track every connected camera's live status (`Online` / `Offline`), IP address, and check timestamp.
* Automated & Manual Scanning: Supports both manual one-click checks and continuous background auto-scanning at customizable intervals (15s, 30s, 1m, 5m, or 10m), displaying live KPI counters for Total, Online, and Offline channels.
* Instant Telegram Alerts: Automatically notifies IT administrators via Telegram Bot API whenever a camera goes offline, with built-in duplicate-alert suppression and one-click alert testing.
* Persistent Auto-Save Configuration: Automatically saves and reloads NVR IP, Username, Bot Token, Chat ID, and scan interval locally in `cctv_config.json`.
* CSV Offline Report Export: Exports a timestamped CSV report of all offline cameras for maintenance tracking.
## Application Preview
![CCTV Command Center Screenshot](Screenshot.png)
