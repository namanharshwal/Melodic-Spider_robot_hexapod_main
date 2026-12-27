# Spider Robot — Documentation, Papers & Technical Reports

Organized public documentation suite for the **18-DOF Autonomous Hexapod Spider Robot** (`Jetson Eagle 101 · SICK MultiScan 100 · Hiwonder LSC-32 · OPC-UA / Swarmy Studio`), authored by **Mr. Naman Sain (Naman Harshwal)** and **Mr. Souvik Mallik** (NIET, NIMS University Rajasthan, Jaipur).

> **Excluded by Design (IP & Security):**  
> Patent/IDF filings (`IPO_Form2_*`, `NIMS_Invention_Disclosure_Form_*`, and `fig8_patent_kinematic_geometry.png`) and raw chat transcripts (which contain API keys/tokens) are intentionally **not** included in this public repository.

## Folder Structure

| Folder | Contents | Notes |
| :--- | :--- | :--- |
| **`01_Journals/`** | `Journal1_Kinematic_Thermal_Proprioceptive_SLAM`, `Journal2_FaultTolerant_Actuation_Supervisory_OPCUA` (`.md`, `.docx`, `.html`, `.pdf`) | 2 archival IEEE-style journals *(note: Nov 26 compiled PDF/DOCX exports pending PaperOrchestra layout/math re-compile)* |
| **`02_Articles/`** | `Article1_HeavyPayload_Hexapod_System_Feature`, `Article2_COTS_Retrofit_Safety_Industrial_Integration` (`.md`, `.docx`, `.html`, `.pdf`) | 2 technical feature articles *(note: Nov 26 compiled PDF/DOCX exports pending PaperOrchestra layout/math re-compile)* |
| **`03_IEEE_Papers_1_to_7/`** | `IEEE_Paper1`–`IEEE_Paper7` (`.md`, `.docx`, `.html`, `.pdf` — **28 files**) | Complete verified 7-paper IEEE robotics suite |
| **`04_Engineering_Calculations_and_Setup/`** | `Spider_Robot_Calculations.{md,docx,pdf,_final.html}`, `Spider_Robot_Research_And_Setup.md`, `Robot_Hotspot_Setup_Guide.md`, `TigerVNC_Setup_README.md` | Master engineering math, setup notes, hotspot & VNC guides |
| **`05_Previous_Papers_Nov7/`** | `IEEE_Conference_Research_Paper.{md,docx,html,pdf}`, `IEEE_TRO_Journal_Article.{md,docx,html,pdf}` | Canonical Nov 7 non-patent drafts (byte-identical duplicates `Spider_Robot_Research_Paper.*` / `Spider_Robot_Journal_Article.*` deduplicated) |
| **`figures/`** | `fig1`–`fig7` (`300 DPI` PNG schematics & quantitative plots) | Referenced relative to `01_Journals/` and `02_Articles/` via `../figures/` |

## `03_IEEE_Papers_1_to_7/` Index

1. `IEEE_Paper1_Proprioception_Telemetry` — Multiplexed 16-bit wiper telemetry & stall reflex
2. `IEEE_Paper2_Wave_Kinematics_Thermal` — Pentapod wave kinematics & electro-thermal stabilization
3. `IEEE_Paper3_Edge_SLAM_Self_Filtering` — Cylindrical self-filtering & dual-manifold 3D SLAM
4. `IEEE_Paper4_Fault_Tolerant_Serial_Bridge` — 9600-baud `bytearray` bridging & mixed-servo safety governor
5. `IEEE_Paper5_Zero_Jerk_Trajectory_Filtering` — Hermite smoothstep ramps & cascaded IIR trajectory filters
6. `IEEE_Paper6_Kinematic_Odometry_Fusion` — Magnetically immune dorsal LiDAR-IMU deadband odometry
7. `IEEE_Paper7_OPCUA_Web_Supervisory_Control` — JWT web portal, `pgrep` serial lock, pin-fenced OPC-UA & Swarmy Studio DAGs
