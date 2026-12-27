<div align="center">

<img src="assets/hexapod_logo.png" alt="Spider Robot — 18-DOF Hexapod REV 3.0 Logo (Real URDF Render)" width="290" />

# Spider Robot — Autonomous 18-DOF Hexapod Platform

**Closed-Loop Proprioception · Pentapod Wave Kinematics · Dual-Manifold 3D SLAM · Industrial OPC-UA Supervision**

![ROS Melodic](https://img.shields.io/badge/ROS-Melodic%20%28Ubuntu%2018.04%29-22314E?style=flat-square&logo=ros)
![Gazebo 9](https://img.shields.io/badge/Gazebo-9.x-F58220?style=flat-square)
![DOF](https://img.shields.io/badge/Actuation-18--DOF%20Hexapod-0F172A?style=flat-square)
![URDF](https://img.shields.io/badge/URDF-REV%203.0%20%28SolidWorks%202024%29-F5C740?style=flat-square)
![Compute](https://img.shields.io/badge/Edge%20Compute-Jetson%20Eagle%20101%20%284%20GB%29-76B900?style=flat-square&logo=nvidia)
![LiDAR](https://img.shields.io/badge/LiDAR-SICK%20MultiScan%20100%20%2816--Layer%29-007CC1?style=flat-square)
![OPC-UA](https://img.shields.io/badge/Industry%204.0-OPC--UA%20%28IEC%2062541%29-0EA5E9?style=flat-square)

**Ethical Robotics · NIMS University Rajasthan, Jaipur**  
*Maintainers: **Naman Sain (Naman Harshwal)** — ROS Full Stack & Software-Hardware Integration · **Souvik Mallik** — Embedded Systems & Hardware*

</div>

---

## Table of Contents

1. [Overview & REV 3.0 URDF Showcase](#1-overview--rev-30-urdf-showcase)
2. [System Architecture](#2-system-architecture)
3. [Hardware Specifications & URDF Model (REV 3.0)](#3-hardware-specifications--urdf-model-rev-30)
4. [Engineering Calculations & Mathematical Foundations](#4-engineering-calculations--mathematical-foundations)
5. [Capabilities & Task Workflows](#5-capabilities--task-workflows)
6. [Complete Command Reference](#6-complete-command-reference)
7. [Joint Mapping, Servo IDs & TF Tree](#7-joint-mapping-servo-ids--tf-tree)
8. [Web Dashboard, OPC-UA & Swarmy Studio](#8-web-dashboard-opc-ua--swarmy-studio)
9. [Repository Structure & Saved Maps](#9-repository-structure--saved-maps)
10. [Troubleshooting & Critical Hardware Safety](#10-troubleshooting--critical-hardware-safety)
11. [Authors & Acknowledgements](#11-authors--acknowledgements)

---

## 1. Overview & REV 3.0 URDF Showcase

This repository is the complete ROS Melodic workspace for an **18-DOF autonomous hexapod spider robot** built to carry an industrial 16-layer 3D LiDAR (**SICK MultiScan 100**) on a **4 GB ARM edge computer** (**Jetson Eagle 101**) using commodity PWM servos retrofitted with external **16-bit I2C potentiometer feedback**.

It unifies:
- **SolidWorks 2024 REV 3.0 URDF (`hexapod_spider_description`)** with 48 visual sub-meshes, 16 CAD colors, hollow black rubber ball shoes, 112 stainless M3 fasteners, and an obsidian/gold front nameplate.
- **Analytical 3D Cartesian Delta-IK + Pentapod Metachronal Wave Gait ($\beta = 5/6$)** designed to eliminate servo thermal runaway under heavy dorsal perception payloads.
- **Deterministic 9600-baud LSC-32 UART Bridge** with Python 2.7 `bytearray` framing, mixed $270^\circ / 180^\circ$ stroke compensation, and passive slew/limit protection.
- **Dual-Manifold Edge 3D SLAM** decoupling planar `odom → base_footprint → base_link` 2D graph matching (`slam_toolbox`) from tilt-aware `odom → base_link_3d` volumetric mapping (`octomap_server`), paired with a $0.450\text{ m}$ cylindrical leg self-filter.
- **Autonomous Frontier Exploration & Waypoint Navigation** (`move_base` + `amcl` + `explore_lite`).
- **Full-Stack Web Supervisory Console, OPC-UA Bridge & Swarmy Studio** (`React/Vite` + `Express/SQLite/JWT` + `IEC 62541 OPC-UA` with pin-fenced GPIO `[20, 30]`).

<div align="center">
  <img src="assets/hexapod_urdf_views.png" alt="HEXAPOD_SPIDER_DESCRIPTION REV 3.0 SolidWorks URDF — Real RViz Mesh Renders (Isometric 3/4, Front Elevation, Top-3/4)" width="100%" />
  <br />
  <sub><em>Real RViz renders of <code>hexapod_spider_description/urdf/hexapod_spider_description.urdf</code> in the recommended standing stance (<code>coxa = 0°</code>, <code>femur = +25°</code>, <code>tibia = +65°</code>, chassis height <code>188.9 mm</code>).</em></sub>
</div>

---

## 2. System Architecture

```mermaid
flowchart LR
  subgraph SENSORS["Perception & Proprioception"]
    L["SICK MultiScan 100\n16-Layer 3D LiDAR + IMU\n192.168.0.1 (UDP COPA)"]
    ADC["TCA9548A (0x70)\n+ 6x ADS1115 (0x48)\n18 Wiper Taps · 20 Hz"]
  end

  subgraph JETSON["Jetson Eagle 101 · 4 GB · ROS Melodic (use_sim_time=false)"]
    FLT["mapping_filter.py\nFloor Reject + 0.45 m Self-Filter\nworld → cloud / cloud_flat"]
    ODO["spider_odometry.py\n30 Hz Deadband IMU Odom\nbase_footprint + base_link_3d"]
    SLAM["slam_toolbox (2D SE2)\noctomap_server (3D 5 cm)"]
    NAV["move_base + amcl\n+ explore_lite"]
    GAIT["spider_gait_engine.py\n50 Hz Wave IK + Delta Posture\n5s Zero + 2s S-Curve"]
    GOV["motor_safety_governor.py\nJoint Clamps + 0.20 rad/tick"]
    BRG["joint_state_urdf_bridge.py\nLegacy ↔ REV 3.0 Names\nTibia Sign (-1) + GZ Relay"]
    UART["lsc32_hardware_bridge.py\n10 Hz · 61 B bytearray\n9600 baud (63.54% Load)"]
  end

  subgraph ACT["Actuation & Supervision"]
    LSC["Hiwonder LSC-32\n3-Wire UART (No +5V)\n18x Digital Servos"]
    WEB["Web Portal (TCP 3001)\nReact/Vite + Express/JWT\nVNC :99 / port 5905"]
    OPC["OPC-UA Bridge (TCP 4840)\nSpiderAMR · Pin Fence [20..30]\nSwarmy Studio DAG"]
  end

  L --> FLT
  L --> ODO
  FLT --> SLAM
  ODO --> SLAM
  SLAM --> NAV
  NAV -->|/cmd_vel| GAIT
  NAV -->|/cmd_vel| ODO
  GAIT --> GOV
  GAIT --> BRG
  BRG --> RVIZ["RViz / robot_state_publisher\n(REV 3.0 URDF)"]
  GAIT --> UART
  ADC -->|real_feedback_publisher.py| BRG
  UART -->|/dev/ttyUSB0| LSC
  WEB <-->|rosbridge / CLI| JETSON
  OPC <-->|/move_base_simple/goal\n/amcl_pose · /spider/*| JETSON
```

---

## 3. Hardware Specifications & URDF Model (REV 3.0)

### 3.1 Core Platform Hardware

| Subsystem | Specification | Interface / Notes |
| :--- | :--- | :--- |
| **Onboard Computer** | NVIDIA Jetson Eagle 101 (4 GB LPDDR4, 128 GB SD) | Ubuntu 18.04 / ROS Melodic (headless hardware mode) |
| **Power Supply** | 12 V 5400 mAh LiPo battery + isolated dual-rail bucks | `6.60 V` actuator rail · `5.0 V` logic/ADC rail (star ground) |
| **3D LiDAR** | SICK MultiScan 100 (16-layer 3D LiDAR + dorsal IMU) | Ethernet: LiDAR `192.168.0.1` ↔ Jetson `192.168.0.10/24` |
| **Servo Controller** | Hiwonder LSC-32 (32-ch serial servo board) | `/dev/ttyUSB0`, `9600 baud`, **3-wire `TXD/RXD/GND` only** |
| **Actuators** | 18 smart/digital PWM servos (6 legs × 3 DOF) | Mixed field set: `16× 270°` + `2× 180°` rear femurs (`lr`, `rr`) |
| **Proprioceptive ADCs** | `1× TCA9548A` I2C mux + `6× ADS1115` 16-bit ADCs | I2C Bus 1: MUX `0x70` (ch `0,1,2,5,6,7`), ADCs `0x48` |

### 3.2 `hexapod_spider_description` (REV 3.0 SolidWorks 2024 URDF)

| Parameter | Verified REV 3.0 Value |
| :--- | :--- |
| **Kinematic Structure** | `34` links · `33` joints (`18` revolute, `15` fixed) · `48` visual sub-meshes · `16` CAD materials (`67` mesh refs total incl. collisions) |
| **URDF Assembly Mass** | **`3.221743 kg`** (`3.222 kg`; `base_link` = `2.064031 kg`, incl. fasteners, nameplate & 6× `27.6 g` ball shoes) |
| **Full Field Mass (w/ Battery & Payload)** | **`4.50 kg`** (`3.30 kg` chassis/electronics/LiPo + `1.20 kg` SICK MultiScan 100; used in thermal & stability analysis below) |
| **Link Lengths (REV 3.0 CAD)** | Coxa **`34.00 mm`** · Femur **`89.40 mm`** · Tibia **`116.58 mm`** (ball center) / **`149.08 mm`** (outer Ø65 mm contact) |
| **Coxa Mount Coordinates (`base_link`)** | Front/Rear: `X = ±120.50 mm, Y = ±59.50 mm` · Middle: `X = 0.00 mm, Y = ±101.00 mm` |
| **Foot Shoes (6×)** | Hollow matte-black rubber: OD `Ø65.00 mm`, ID `Ø60.00 mm`, wall `2.50 mm` (Gazebo: `mu1=mu2=1.8, kp=250000, kd=15, r=0.0325 m`) |
| **Front Chest Nameplate** | `50.0 × 24.0 × 2.8 mm`, obsidian base + 3D brushed gold text at `xyz = [0.12105, 0.00000, 0.05535] m` |
| **Fasteners** | `112×` (`56×` ISO 4762 M3×12 SHCS + `56×` ISO 4032 M3 hex nuts) |
| **Key URDF Frames (REP-103)** | `base_footprint → base_link` (`z = +0.188862 m`) · `base_link → lidar_link` (`z = +0.188755 m`) · `base_link → imu_link` (`z = +0.025 m`) |
| **Joint Axes & CAD Limits** | Coxa `[0,0,1]`: `±20° (±0.3491 rad)` · Femur `[0,1,0]`: `±75° (±1.3090 rad)` · Tibia `[0,1,0]`: `±85° (±1.4835 rad)` |
| **Actuator Spec in URDF** | `RDS3115 MG`: `effort = 1.471 N·m` (15 kg·cm), `velocity = 6.28 rad/s` |
| **Recommended Standing Pose** | `coxa = 0°`, `femur = +25° (+0.4363 rad)`, `tibia = +65° (+1.1345 rad)` → chassis height **`188.9 mm`** (`fl_foot_link z = +0.002 m`) |

> **Transparency Note — CAD vs. Live Python Script Constants:**  
> `hexapod_spider_description` (REV 3.0) exports CAD dimensions `(34.00, 89.40, 116.58) mm` and `lidar_link z = 0.188755 m` (which static SLAM TFs already use). The existing live `spider_gait_engine.py` still uses earlier link lengths `(54.0, 66.0, 120.0) mm`, and `mapping_filter.py` still uses `lidar_height = 0.15 m`. Both work safely with `joint_state_urdf_bridge.py` translating joint names and flipping the tibia sign (`-1`); update those constants only after verifying clearance on physical hardware.

---

## 4. Engineering Calculations & Mathematical Foundations

### 4.1 Denavit-Hartenberg (D-H) Forward Kinematics

For a 3-DOF leg with link lengths $(l_1, l_2, l_3)$, letting $c_i = \cos\theta_i$, $s_i = \sin\theta_i$, $c_{23} = \cos(\theta_2+\theta_3)$, $s_{23} = \sin(\theta_2+\theta_3)$, and foot tip coordinates $p_x = c_1(l_1 + l_2 c_2 + l_3 c_{23})$, $p_y = s_1(l_1 + l_2 c_2 + l_3 c_{23})$, $p_z = l_2 s_2 + l_3 s_{23}$:

| Joint | Link Length $a_i$ | Twist $\alpha_i$ | Offset $d_i$ | Angle $\theta_i$ |
| :--- | :---: | :---: | :---: | :--- |
| **1 — Coxa** | $l_1$ (`0.034 m` REV 3.0 / `0.054 m` live IK) | $+\pi/2$ | `0` | $\theta_1$ (horizontal azimuth) |
| **2 — Femur** | $l_2$ (`0.0894 m` REV 3.0 / `0.066 m` live IK) | `0` | `0` | $\theta_2$ (sagittal lift) |
| **3 — Tibia** | $l_3$ (`0.1166 m` REV 3.0 / `0.120 m` live IK) | `0` | `0` | $\theta_3$ (knee flexion) |

$$\mathbf{T}_3^0 = \begin{bmatrix} c_1 c_{23} & -c_1 s_{23} & s_1 & p_x \\ s_1 c_{23} & -s_1 s_{23} & -c_1 & p_y \\ s_{23} & c_{23} & 0 & p_z \\ 0 & 0 & 0 & 1 \end{bmatrix}$$

### 4.2 Analytical Closed-Form Inverse Kinematics & Delta-IK Posture Preservation

Given local target foot coordinate $(x, y, z)$ relative to the coxa origin (local $y$ outward, $x$ tangential, $z$ downward), `spider_gait_engine.py` avoids iterative Jacobian divergence and singularities via Law-of-Cosines clamping ($L_{\max} = l_2 + l_3 - 0.001\text{ m}$):

$$\theta_1 = \operatorname{atan2}(x, y), \qquad r = \sqrt{x^2 + y^2} - l_1, \qquad L = \min\!\left(\sqrt{r^2 + z^2},\; l_2 + l_3 - 0.001\right)$$

$$\alpha = \operatorname{atan2}(z, r), \qquad \beta_{\text{tri}} = \arccos\!\left(\operatorname{clamp}\!\left(\frac{l_2^2 + L^2 - l_3^2}{2 l_2 L},\,-1,\,1\right)\right)$$

$$\gamma_{\text{tri}} = \arccos\!\left(\operatorname{clamp}\!\left(\frac{l_2^2 + l_3^2 - L^2}{2 l_2 l_3},\,-1,\,1\right)\right), \qquad \theta_2 = \alpha - \beta_{\text{tri}}, \qquad \theta_3 = \gamma_{\text{tri}} - \pi$$

**Delta-IK** preserves a calibrated high-clearance standing posture $\mathbf{q}_{\text{stand}} = [0.0,\; +0.8,\; -0.8]^T\text{ rad}$ (legacy convention; maps to $[0.0,\; +0.8,\; +0.8]^T$ in REV 3.0 URDF) without distorting Cartesian stride geometry:

$$\mathbf{q}_{\text{cmd}, i}(t) = \mathbf{q}_{\text{stand}} + \mathbf{f}_{\text{IK}}\!\left(\mathbf{p}_{\text{local}, i}(t)\right) - \mathbf{f}_{\text{IK}}\!\left(\mathbf{p}_0\right)$$

**Global Twist → Local Leg Frame & Tangential Turning:**  
For each leg mounted at $\theta_{\text{leg}} \in \{+45^\circ, 0^\circ, -45^\circ, +135^\circ, +180^\circ, +225^\circ\}$, with cosine-ease sweep $s(\phi) = -\cos(\pi\phi)$ in swing and $\cos(\pi\phi)$ in stance:

$$\Delta x_{\text{local}} = -\Delta x_g \sin\theta_{\text{leg}} + \Delta y_g \cos\theta_{\text{leg}} + s(\phi)\,v_t\,S_t, \qquad \Delta y_{\text{local}} = \Delta x_g \cos\theta_{\text{leg}} + \Delta y_g \sin\theta_{\text{leg}}$$

with default gait scales: $T = 0.8\text{ s}$, $S_x = 0.05\text{ m}$, $S_y = 0.02\text{ m}$, $S_t = 0.04\text{ m}$, swing height $h_{\text{sw}} = 0.04\text{ m}$, stance yaw relief lift $\Delta z_{\text{turn}} = 0.015\text{ m}$.

### 4.3 Pentapod Metachronal Wave Gait & Smooth Startup Ramp

Only **1 of 6 legs** swings at any instant (`duty factor` $\beta = 5/6 = 0.833$, swing fraction $1/6 = 16.7\%$). Phase offsets follow the non-adjacent order:

$$\phi = \left\{\text{LF}: 0,\;\text{RM}: \tfrac{1}{6},\;\text{LR}: \tfrac{2}{6},\;\text{RF}: \tfrac{3}{6},\;\text{LM}: \tfrac{4}{6},\;\text{RR}: \tfrac{5}{6}\right\}$$

On startup and shutdown (`SIGINT`), the gait engine holds flat `0.0 rad` for `5.0 s`, then ramps over `2.0 s` using the cubic Hermite S-curve implemented in `spider_gait_engine.py`:

$$s_3(p) = 3p^2 - 2p^3, \quad p \in [0, 1]$$

*(For zero-boundary acceleration profiles in research papers, the quintic upgrade $s_5(p) = 6p^5 - 15p^4 + 10p^3$ additionally enforces $s_5''(0) = s_5''(1) = 0$.)*

### 4.4 Electro-Thermal Winding Model & Stability Margins ($4.50\text{ kg}$ Field Load)

Modeling each femur actuator as a lumped RC thermal circuit ($R_a = 1.58\,\Omega$, $K_t = 0.996\text{ N}\cdot\text{m/A}$, $R_{\text{th}} = 8.85\text{ °C/W}$, $C_{\text{th}} = 14.5\text{ J/°C}$, $\tau_{\text{th}} = 128.3\text{ s}$) under total field weight $W = m g = 4.50 \times 9.81 = 44.15\text{ N}$ and dorsal COM height $z_{\text{COM}} = 0.180\text{ m}$:

$$C_{\text{th}}\frac{dT_w}{dt} = I^2 R_a - \frac{T_w - T_{\text{amb}}}{R_{\text{th}}}, \qquad I = \frac{\tau}{K_t}, \qquad ESM = \min_j \, W\!\left(\sqrt{d_j^2 + z_{\text{COM}}^2} - z_{\text{COM}}\right)$$

| Locomotion Gait | Stance Legs | Peak Femur Torque | Armature Current | Joule Heat $I^2 R_a$ | Equilibrium Temp. | Static Margin ($SM$) | Energy Margin ($ESM$) | Max Safe Slope |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tripod ($\beta = 0.500$)** | 3 | `2.49 N·m` | `2.50 A` | `9.87 W` | `112.4 °C` *(fails @ 178 s)* | `56.6 mm` | `0.701 J` | `6.5°` |
| **Pentapod Wave ($\beta = 5/6$)** | **5** | **`1.40 N·m`** | **`1.406 A`** | **`3.12 W`** | **`48.2 °C`** *(continuous)* | **`118.0 mm`** | **`2.765 J`** | **`18.2°`** |
| **Improvement** | +2 legs | **−43.6%** | **−43.8%** | **−68.4%** | **Safe (< 110 °C)** | **+108.5%** | **+294.4%** | **+11.7°** |

### 4.5 9600-Baud UART Channel Capacity & Mixed Servo Scaling

On an 8N1 link ($10\text{ bits/byte}$) at $B = 9600\text{ bps}$, physical byte throughput is $C_{\text{byte}} = 960.0\text{ B/s}$. A synchronized 18-servo `CMD_MULT_SERVO_MOVE` frame contains $L_{\text{wire}} = 7 + 3 \times 18 = 61\text{ bytes}$ (`0x55 0x55 0x3B 0x03 0x12 T_L T_H ...`):

$$t_{\text{tx}} = \frac{61}{960.0} = 63.54\text{ ms}, \qquad f_{\max} = \frac{1}{t_{\text{tx}}} = 15.738\text{ Hz}$$

| Operating Rate | Period $T_{\text{op}}$ | Bus Utilization $\eta$ | Scheduling Slack | Status |
| :---: | :---: | :---: | :---: | :--- |
| `5.0 Hz` | `200.0 ms` | `31.77%` | `+136.46 ms` | Conservative |
| **`10.0 Hz` (configured)** | **`100.0 ms`** | **`63.54%`** | **`+36.46 ms`** | **Deterministic (`move_time = 100 ms`)** |
| `50.0 Hz` (unthrottled) | `20.0 ms` | `317.71%` | `-43.54 ms` | **FIFO Overflow & Servo Jitter** |

Pulse-width mapping clamps angles to `[-1.30, +1.30] rad` and compensates mixed $270^\circ$ vs. replaced $180^\circ$ rear femurs (`j_thigh_lr`, `j_thigh_rr`):

$$P(\theta, j) = \operatorname{clamp}\!\left(1500 + \left\lfloor \frac{1000\,\theta_{\text{sat}}}{\phi_j} \right\rfloor,\; 500,\; 2500\right), \qquad \phi_j = \begin{cases} 1.57079\text{ rad} \; (636.62\;\mu\text{s/rad}), & j \in \{\text{j\_thigh\_lr},\,\text{j\_thigh\_rr}\} \\ 2.35619\text{ rad} \; (424.41\;\mu\text{s/rad}), & \text{all other 16 joints} \end{cases}$$

### 4.6 Multiplexed 16-Bit I2C Proprioception

Six `ADS1115` converters behind a `TCA9548A` (`0x70`, channels `0, 1, 2, 5, 6, 7`) operate single-shot at `±4.096 V` FSR and `860 SPS` (`0x8000 | mux | 0x0200 | 0x0100 | 0x00E0 | 0x0003`), polled at `20 Hz` by `real_feedback_publisher.py`:

$$q_{\text{LSB}} = \frac{4.096\text{ V}}{2^{15}} = 125.0\;\mu\text{V/count}, \qquad \theta_{\text{lin}}(V) = \theta_{\min} + \frac{V - V_{\min}}{V_{\max} - V_{\min}}\,(\theta_{\max} - \theta_{\min})$$

*(Live `servo_feedback_reader.py` runs the linear mapping above with measured `lr` endpoints `0.081–3.013 V` and `±1.57079 rad` ranges for `j_thigh_lr`/`j_thigh_rr`; 2nd-order OLS calibration achieves `±0.14°` peak error in bench studies.)*

### 4.7 LiDAR Self-Filtering, Deadband Odometry & Discrete IIR Filters

- **Floor Rejection & Cylindrical Leg Self-Filter (`mapping_filter.py`):** Projects each beam using startup-tared IMU pitch $p$ and roll $r$ (removing the robot's own legs so planners never cage themselves):

$$z_{\text{true}} = h_{\text{lidar}} - x\sin p + y\sin r, \qquad r_{xy} = \sqrt{(x\cos p)^2 + (y\cos r)^2}$$

  Points with $z_{\text{true}} < 0.05\text{ m}$ or $r_{xy} < 0.45\text{ m}$ are discarded (`inf`), and frame IDs are corrected from `"world"` to `"cloud"` / `"cloud_flat"` stamped with Jetson time.
- **Odometry Velocity & Deadband Lock (`spider_odometry.py`, `30 Hz`):** Scales `/cmd_vel` to match physical strides ($v_x^* = 0.125\,u_x$, $v_y^* = 0.050\,u_y$, $\omega^* = 0.40\,u_z$), tracks lag with $\dot{v} = 5.0\,(v^* - v)$, ignores magnetically corrupted `/imu/data` (uses `/multiScan/imu` / `/imu`), and integrates yaw **only** when $|v^*| > 0.001$ or $|v| > 0.01$ to eliminate stationary map smear.
- **Cascaded `50 Hz` IIR Smoothing (`spider_gait_engine.py`):** Velocity filter $\alpha_v = 0.100$ ($\tau_v = \Delta t\frac{1-\alpha_v}{\alpha_v} = 0.180\text{ s}$, $f_{-3\text{dB}} = 0.884\text{ Hz}$, $|H_v(10\text{ Hz})| = 0.088$ / `−21.1 dB`) + joint filter $\alpha_q = 0.500$ ($\tau_q = 0.020\text{ s}$).
- **Motor Safety Governor (`motor_safety_governor.py`, `50 Hz`):** Layer 1 clamps `c1 ∈ [-0.6, +0.6]`, `thigh ∈ [-0.5, +1.2]` (`180° lr/rr ∈ [-0.5, +0.9]`), `tibia ∈ [-1.3, +0.1]` rad; Layer 2 enforces $|\Delta\theta| \le 0.20\text{ rad/tick}$ (`10.0 rad/s`).
- **Jetson 4 GB Edge Memory Budget (Hardware Mode, Gazebo Pruned):**

| Runtime Layer | Resident RAM | Rate |
| :--- | :---: | :---: |
| Linux OS + Compositor | `~620 MB` | Background |
| SICK 3D LiDAR (`sick_scan_xd`) | `~142 MB` | `20 Hz` UDP |
| Gait, Governor & Feedback | `~95 MB` | `50 / 10 / 20 Hz` |
| 2D Graph SLAM (`slam_toolbox`) | `~680 MB` | `20 Hz` $SE(2)$ |
| 3D Octree (`octomap_server`, `0.05 m`) | `~1,420 MB` | `10 Hz` $SE(3)$ |
| Web Portal + OPC-UA Bridge | `~142 MB` | Event / `10 Hz` |
| **Total (Gazebo Disabled)** | **`~3,099 MB (3.03 GiB)`** | **~1 GB headroom** |

---

## 5. Capabilities & Task Workflows

| Capability / Task | How It Works | Primary Launch / Entrypoint |
| :--- | :--- | :--- |
| **3D CAD Inspection (REV 3.0)** | Interactive 18-joint sliders move the real SolidWorks URDF model in RViz with CAD colors and zero hardware risk. | `hexapod_spider_description display.launch` |
| **Gazebo 9 Physics Simulation** | Spawns `hexapod_spider_description.xacro` with `PositionJointInterface`, ball-shoe friction (`mu=1.8`), simulated 2D LiDAR (`/scan`), and IMU (`/imu/data`). | `hexapod_spider_description gazebo.launch` or `phantomx_gazebo phantomx_gazebo.launch` |
| **Manual Teleop + 2D/3D Mapping** | Runs gait engine + LSC-32 bridge + SICK LiDAR + `mapping_filter` + `slam_toolbox` + `octomap_server` + RViz (`RobotModel` enabled). | `hexapod spider_real_robot_slam.launch` |
| **Autonomous Frontier Exploration** | Combines full real-robot SLAM with `move_base` (`TrajectoryPlannerROS`) and `explore_lite` to discover and map unknown rooms automatically. | `hexapod spider_explore.launch` |
| **Autonomous Waypoint Navigation** | Loads saved 2D `.yaml` map + 3D `.bt` octomap, localizes via `amcl`, and plans holonomic trajectories with `move_base` from RViz `2D Nav Goal` or OPC-UA. | `hexapod spider_navigation.launch` |
| **Closed-Loop Encoder Mirroring** | Polls 18 potentiometer wipers via `TCA9548A` + 6× `ADS1115` at `20 Hz`, merges physical angles over simulation fallbacks, and displays real posture in RViz. | `phantomx_gazebo phantomx_rviz_hardware.launch` or `phantomx_test_encoders.launch` |
| **Web Portal & AI Voice Assistant** | Browser SPA (`port 3001`) with JWT login, live map viewer (`.pgm→.png`), VNC RViz stream (`port 5905`), ROS launch/kill controls, and TTS/STT AI chat. | `src/spider_web_backend/server.js` + `src/spider_web_app` |
| **Industrial PLC Automation (OPC-UA)** | Exposes `SpiderAMR` on `opc.tcp://0.0.0.0:4840/freeopcua/server/` for Siemens PLCSIM Advanced with read-only pose and pin-fenced GPIO `[20, 30]`. | `src/spider_web_backend/opcua_server.py` |
| **Visual Mission Workflows** | Executes JSON DAG flows (`START_FLOW`, `go_to_place`, `wait_time`, `LocationAck`, `ConveyorUnlock`, `announce`) with `success`/`failure` branches. | `src/spider_web_backend/spider_workflow_engine.py` |

---

## 6. Complete Command Reference

### 6.1 Environment Setup & Build
```bash
# Source ROS Melodic + workspace
source /opt/ros/melodic/setup.bash
source ~/SD_Storage/catkin_ws/devel/setup.bash

# First-time clone & build (Ubuntu 18.04 / ROS Melodic)
cd ~/SD_Storage/catkin_ws
catkin_make
source ~/SD_Storage/catkin_ws/devel/setup.bash
```

### 6.2 Activate SICK MultiScan 100 Ethernet Profile (`eth0`)
```bash
# Switch eth0 to static 192.168.0.10/24 profile and verify LiDAR reachability
sudo nmcli connection up LiDAR_Connection
ping -c 2 192.168.0.1
```

### 6.3 REV 3.0 URDF Preview & Gazebo 9 Simulation
```bash
# Interactive RViz viewer with 18 joint sliders (no hardware required)
roslaunch hexapod_spider_description display.launch

# Gazebo 9 simulation (native hexapod_spider_description controllers)
roslaunch hexapod_spider_description gazebo.launch

# Gazebo 9 simulation + legacy walker.py relay (uses REV 3.0 URDF)
roslaunch phantomx_gazebo phantomx_gazebo.launch

# Real-hardware joint state publisher (for custom drivers publishing /joint_states)
roslaunch hexapod_spider_description real_hardware_state_publisher.launch use_rviz:=true
```

### 6.4 Real Robot — Manual Teleop & SLAM Mapping
```bash
# Terminal 1: Real hardware + SICK LiDAR + 2D/3D SLAM + RViz (REV 3.0 URDF)
roslaunch hexapod spider_real_robot_slam.launch

# Optional: manual slider control instead of gait engine
roslaunch hexapod spider_real_robot_slam.launch use_gui_sliders:=true

# Optional: render RViz on web dashboard headless VNC (:99 / port 5905)
DISPLAY=:99 roslaunch hexapod spider_real_robot_slam.launch

# Terminal 2: Keyboard teleop
rosrun teleop_twist_keyboard teleop_twist_keyboard.py
```

### 6.5 Autonomous Frontier Mapping (Full Self-Exploration)
```bash
# Ensure LiDAR_Connection is UP and robot has clearance (stands up after 5 s!)
roslaunch hexapod spider_explore.launch
```

### 6.6 Saving 2D & 3D Maps
```bash
# Save 2D occupancy map (into src/hexapod/maps/)
rosrun map_server map_saver -f ~/SD_Storage/catkin_ws/src/hexapod/maps/my_room

# Save 3D OctoMap pointcloud (into src/pointcloud/)
rosrun octomap_server octomap_saver -f ~/SD_Storage/catkin_ws/src/pointcloud/my_room.bt
```

### 6.7 Autonomous Waypoint Navigation
```bash
# Default saved map (src/hexapod/maps/lab_505_marik_center.yaml)
roslaunch hexapod spider_navigation.launch

# Custom map & octomap
roslaunch hexapod spider_navigation.launch \
  map_file:=~/SD_Storage/catkin_ws/src/hexapod/maps/room_404_hostel_shivaji.yaml \
  octomap_file:=~/SD_Storage/catkin_ws/src/pointcloud/room_404_hostel_shivaji.bt
```
*(In RViz: click **2D Pose Estimate** to localize the robot, then **2D Nav Goal** to command navigation.)*

### 6.8 Hardware Diagnostics & Standalone Modes
```bash
# Real robot gait + RViz (no LiDAR/SLAM)
roslaunch phantomx_gazebo phantomx_real_robot_only.launch

# Real robot + ADC encoder feedback + RViz
roslaunch hexapod spider_walk.launch

# Encoder readout viewer in RViz
roslaunch phantomx_gazebo phantomx_rviz_hardware.launch

# Slider-driven hardware & encoder test
roslaunch phantomx_gazebo phantomx_test_encoders.launch
roslaunch phantomx_gazebo phantomx_jspgui_test.launch              # hardware_only
roslaunch phantomx_gazebo phantomx_jspgui_test.launch mode:=both  # Gazebo + hardware

# Dual Gazebo + real robot + keyboard teleop
roslaunch phantomx_gazebo phantomx_real_robot.launch
roslaunch phantomx_gazebo phantom_real_robot.launch

# LiDAR SLAM only (no servos)
roslaunch hexapod spider_mapping.launch

# Raw ADC calibration voltage monitor
rosrun phantomx_gazebo calibrate_sensors.py
```

---

## 7. Joint Mapping, Servo IDs & TF Tree

### 7.1 `joint_state_urdf_bridge.py` & Live LSC-32 Hardware Mapping

`joint_state_urdf_bridge.py` keeps the live LSC-32 bridge and gait engine completely safe while displaying and simulating the new REV 3.0 URDF accurately:

| Leg | Legacy Joint Prefix | REV 3.0 Joint Prefix | Coxa Sign | Femur Sign | Tibia Sign | Live LSC-32 IDs (`C / F / T`) | REV 3.0 README Labels* |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| Front-Left | `*_lf` (`j_c1_lf`, …) | `fl_*_joint` | `+1` | `+1` | **`-1`** | `8 / 7 / 6` | `MG-12 / MG-19 / MG-26` |
| Middle-Left | `*_lm` (`j_c1_lm`, …) | `ml_*_joint` | `+1` | `+1` | **`-1`** | `5 / 4 / 3` | `MG-10 / MG-16 / MG-22` |
| Rear-Left | `*_lr` (`j_c1_lr`, …) | `rl_*_joint` | `+1` | `+1` | **`-1`** | `2 / 1 / 0` (`1` = 180°) | `MG-11 / MG-20 / MG-27` |
| Front-Right | `*_rf` (`j_c1_rf`, …) | `fr_*_joint` | `+1` | `+1` | **`-1`** | `22 / 23 / 24` | `MG-13 / MG-17 / MG-24` |
| Middle-Right | `*_rm` (`j_c1_rm`, …) | `mr_*_joint` | `+1` | `+1` | **`-1`** | `25 / 26 / 27` | `MG-6 / MG-15 / MG-21` |
| Rear-Right | `*_rr` (`j_c1_rr`, …) | `rr_*_joint` | `+1` | `+1` | **`-1`** | `28 / 29 / 30` (`29` = 180°) | `MG-14 / MG-18 / MG-25` |

*\*Physical LSC-32 wiring always uses `lsc32_hardware_bridge.py` IDs unless you physically re-address servos.*

### 7.2 Dual-Manifold TF Tree (No Dual-Parent Conflicts)

```text
map
 └── odom
      ├── base_footprint          (flat 2D: roll=0, pitch=0, z=0  ← spider_odometry.py)
      │    └── base_link          (fixed z=+0.188862 m            ← robot_state_publisher / REV 3.0 URDF)
      │         ├── lidar_link    (fixed z=+0.188755 m            ← URDF)
      │         ├── cloud_flat    (static z=+0.188755 m           ← slam_toolbox 2D scans)
      │         ├── imu_link      (fixed z=+0.025 m               ← URDF)
      │         └── [fl..rr] legs (18 revolute + foot links       ← joint_state_urdf_bridge.py)
      └── base_link_3d            (tilted roll/pitch, z=+0.188862 ← spider_odometry.py)
           └── cloud              (static z=+0.188755 m           ← octomap_server 3D clouds)
```

---

## 8. Web Dashboard, OPC-UA & Swarmy Studio

### Backend Setup (`src/spider_web_backend/`)
```bash
cd ~/SD_Storage/catkin_ws/src/spider_web_backend
cp .env.example .env      # Fill in JWT_SECRET, NVIDIA_API_KEY, optional GEMINI_API_KEY
npm install               # Only needed on fresh clone
node server.js            # Starts Express + SQLite + JWT API on TCP port 3001
```

> **Security:** `.env`, `*.db`, `node_modules/`, and `dist/` are gitignored. Change the default `admin` password seeded in `spider.db` before exposing the portal beyond localhost.

### Frontend (`src/spider_web_app/`)
```bash
cd ~/SD_Storage/catkin_ws/src/spider_web_app
npm install               # Only needed on fresh clone
npm run dev               # Vite dev server (or `npm run build` for production dist/)
```

**Pages & Features:** `App.jsx` (mission console & AI voice chat), `IndustrialMappingPage.jsx`, `RoutePlannerPage.jsx`, `OpcUaPanel.jsx`, `VncViewer.jsx`, `RobotFace.jsx`, `GuidePanel.jsx`, `TourGuide.jsx`, `SettingsPage.jsx`, and `SpiderStudio/` (visual DAG editor).

### OPC-UA Server (`port 4840`) & Workflow Engine
```bash
# Start OPC-UA bridge (Siemens PLCSIM Advanced compatible)
python ~/SD_Storage/catkin_ws/src/spider_web_backend/opcua_server.py
# Endpoint: opc.tcp://0.0.0.0:4840/freeopcua/server/  |  Namespace: http://spider.amr.opcua

# Run a Swarmy Studio workflow graph
python3 ~/SD_Storage/catkin_ws/src/spider_web_backend/spider_workflow_engine.py
```

| `SpiderAMR` Node | Access | ROS Topic / Rule |
| :--- | :---: | :--- |
| `PositionX`, `PositionY`, `Status`, `TaskProgress` | Read-Only | `/amcl_pose`, `/spider/status`, `/spider/task_progress` |
| `CommandX`, `CommandY`, `TriggerMove` | R/W Latch | Publishes `/move_base_simple/goal` & resets `False` |
| `TaskCommand`, `TriggerTask` | R/W Latch | Publishes `/spider/task_trigger` & resets `False` |
| `IOPin`, `IOState`, `TriggerIO` | R/W Latch | **Pin-fenced: only `20 <= IOPin <= 30` permitted** |

---

## 9. Repository Structure & Saved Maps

```text
catkin_ws/
├── assets/
│   ├── hexapod_logo.png                # README emblem rendered from REV 3.0 URDF
│   └── hexapod_urdf_views.png          # 3-view RViz URDF showcase banner
├── docs/                               # Journals, articles, IEEE Papers 1-7, calculations, setup guides & figures (see docs/README.md)
├── spider_reinforcement_learning_data/
│   └── experience_replay.jsonl         # Conversational RL replay log
└── src/
    ├── hexapod_spider_description/     # Active REV 3.0 SolidWorks URDF package (34 links, 67 meshes)
    ├── phantomx_description/           # Legacy URDF retained as rollback backup & run_depend
    ├── hexapod/
    │   ├── launch/                     # spider_real_robot_slam, spider_explore, spider_navigation, spider_walk, ...
    │   ├── maps/                       # lab_505_marik_center.{pgm,png,yaml}, room_404_hostel_shivaji.{pgm,png,yaml}
    │   ├── param/                      # costmap_common, local/global_costmap, base_local_planner
    │   └── rviz/spider.rviz            # SLAM/Nav RViz config with RobotModel enabled
    ├── pointcloud/                     # lab_505_marik_center.bt, room_404_hostel_shivaji.bt
    ├── phantomx_gazebo/                # Gait engine, safety governor, odometry, filter, LSC-32 & URDF bridges
    ├── phantomx_control/               # Legacy Gazebo control configs
    ├── sick_scan_xd/                   # SICK MultiScan 100 driver
    ├── spider_web_app/                 # React/Vite dashboard & Swarmy Studio UI
    ├── spider_web_backend/             # Express/JWT API, OPC-UA server, DAG workflow engine (.env.example)
    └── SPIDER_ROBOT_KINEMATICS.md      # Additional kinematics notes
```

---

## 10. Troubleshooting & Critical Hardware Safety

- **Continuous LSC-32 beep (low voltage alarm):** Main 12 V LiPo battery is disconnected or switched off while USB-TTL supplies 5 V. **Never connect the red `+5V` VCC wire** on the USB-to-TTL cable to the LSC-32 board—use `TXD`, `RXD`, and `GND` only.
- **Short LSC-32 beeps / twitching / "dancing":** Corrupted UART framing or Python 2.7 `bytes([...])` ASCII bug. Always use `bytearray([...])` and keep the `10 Hz` (`100 ms`) rate limiter in `lsc32_hardware_bridge.py`.
- **`ping 192.168.0.1` fails / no LiDAR pointcloud:** `eth0` often defaults to DHCP (`Internet_Connection`). Run `sudo nmcli connection up LiDAR_Connection` (`192.168.0.10/24`).
- **Dual-parent TF warning on `base_link`:** Ensure `spider_odometry` runs with `publish_base_footprint:=true` whenever `hexapod_spider_description` is loaded (`spider_real_robot_slam.launch` and `spider_navigation.launch` already set this).
- **Robot stands up immediately after launching SLAM/Explore:** Clear space around all 6 legs before running `spider_real_robot_slam.launch`, `spider_explore.launch`, or `spider_navigation.launch`—`spider_gait_engine.py` holds zero for `5 s` then lifts over `2 s`.
- **Map YAML paths:** Both saved `.yaml` files in `src/hexapod/maps/` now use portable relative `image:` paths (`lab_505_marik_center.pgm`, `room_404_hostel_shivaji.pgm`), and `spider_navigation.launch` defaults to `$(find hexapod)/maps/lab_505_marik_center.yaml`.
- **No RViz window over SSH:** Export `DISPLAY=:2.0` (desktop VNC port `5902`) or `DISPLAY=:99` (web dashboard headless VNC port `5905`).
- **`/dev/ttyUSB0` permission denied:** Confirm user belongs to `dialout` (`groups` → `sudo usermod -aG dialout $USER`).

---

## 11. Authors & Acknowledgements

- **Naman Sain (Naman Harshwal)** — ROS Full Stack, Kinematics, SLAM, Web/OPC-UA Integration, REV 3.0 SolidWorks CAD & URDF
- **Souvik Mallik** — Embedded Systems, Hardware Retrofitting & Power/Actuation Maintenance
- **Affiliation:** Robotics and Autonomous Systems Laboratory, Dept. of Computer Science & Engineering, NIET, NIMS University Rajasthan, Jaipur, India
- **Upstream Packages Used:** `sick_scan_xd`, `slam_toolbox`, `octomap_server`, `move_base`, `explore_lite`, `rosbridge_suite`, `freeopcua`

<div align="center"><sub>Built by Ethical Robotics · 18-DOF Spider Robot Platform (REV 3.0)</sub></div>
