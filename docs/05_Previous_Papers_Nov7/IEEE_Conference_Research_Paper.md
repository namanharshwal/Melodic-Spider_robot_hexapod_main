# Design and ROS Integration of an Autonomous 18-DOF Hexapod Platform with Low-Cost Proprioceptive Feedback, Payload-Balanced Wave Kinematics, and Edge-AI 3D SLAM Perception

**Naman Sain**, Student Member, IEEE, and **Souvik Mallik**, Member, IEEE  
*Department of Computer Science and Engineering, NIMS Institute of Engineering and Technology*  
*NIMS University Rajasthan, Jaipur, India*  
Emails: naman.sain@nimsuniversity.org, souvik.mallik@nimsuniversity.org

---

*Abstract*—Terrain-adaptable legged robotic platforms are critical for search-and-rescue, industrial inspection, and hazardous environment exploration. However, the commercial barrier of closed-loop smart actuators (USD 250 to USD 450 per actuator) renders 18-degree-of-freedom (18-DOF) hexapods economically prohibitive (USD 4,500 to USD 8,100 for actuation alone). Standard open-loop digital servos (USD 5.00 per unit) lack proprioceptive joint feedback, blinding high-level kinematic solvers to ground reaction collisions, mechanical drift, and motor stall. This paper presents the design, kinematic formulation, and Robot Operating System (ROS) integration of an autonomous 18-DOF hexapod platform powered by an NVIDIA Jetson Eagle 101 edge microcomputer. We introduce a novel, low-cost hardware telemetry modification that extracts real-time angular positions directly from internal potentiometer wiper pins, feeding a multiplexed 16-bit analog-to-digital converter (ADS1115) pipeline over I2C, publishing calibrated joint-state telemetry at sub-40 ms latency. To support an industrial 4.50 kg SICK MultiScan 100 16-layer 3D LiDAR payload (constituting 65.2% of the total 6.90 kg system mass), we formulate a pentapod metachronal wave gait with duty factor 5/6 that reduces actuator torque demands by 43.6% compared to conventional tripod gaits, preventing thermal runaway while doubling static stability margins to 118.0 mm. A dual-manifold coordinate transform architecture decouples 2D graph SLAM from 3D volumetric octree mapping, and a 0.450 m cylindrical self-filter eliminates costmap occlusion artifacts caused by swinging appendages. Experimental benchmarks validate stable omnidirectional locomotion at 0.05 m/s, continuous 5 cm voxel mapping, and real-time supervisory web control.

*Index Terms*—Actuator telemetry, autonomous hexapod, edge robotics, inverse kinematics, Jacobian matrix, LiDAR SLAM, metachronal wave gait, proprioception, static stability margin.

---

## I. INTRODUCTION

LEGGED locomotion provides superior traversability over wheeled and tracked mechanisms in unstructured and fragmented terrains, such as disaster rubble, staircases, and subterranean industrial tunnels [1]. Hexapod robots, inspired by insect arthropods, exhibit intrinsic static stability: by maintaining three or more non-collinear foot contacts on the substrate, the platform forms a convex support polygon that encloses the Center of Mass (CoM) without requiring continuous dynamic balance control [2].

However, field deployment of multi-legged platforms faces a severe economic and architectural dichotomy:
1. *High-Cost Proprietary Actuation:* Commercial smart actuators (such as Dynamixel MX-28, XM430, and HEBI robotics modules) integrate high-resolution absolute magnetic encoders, embedded PID controllers, and digital bus transceivers. An 18-DOF hexapod utilizing such actuators incurs an actuator-only expenditure of USD 4,500 to USD 8,100, placing them beyond the reach of resource-constrained academic and industrial research laboratories [3].
2. *Open-Loop Instability in Budget Platforms:* Conventional low-cost platforms employ open-loop digital Pulse Width Modulation (PWM) servos (e.g., RDS3115MG at USD 5.00 per unit). While budget-accessible (USD 90 total actuation cost), these servos possess zero external feedback telemetry. High-level kinematic controllers cannot ascertain whether joint trajectories are achieved, whether feet have achieved solid ground contact, or whether an actuator is stalling against a structural obstacle [4].
3. *Edge Computational Bottlenecks:* Incorporating industrial-grade 3D perception on walking platforms introduces severe computational and physical loads. An industrial multi-beam 3D LiDAR (such as the SICK MultiScan 100, mass $m = 4.50$ kg) generates over 300,000 spatial points per second, consuming immense memory and CPU bandwidth on embedded microcomputers (e.g., NVIDIA Jetson with 4GB RAM) while severely elevating the system's Center of Mass ($Z_c = 0.150$ m) [5].

To resolve these interconnected challenges, this paper presents the following core contributions:
- A non-destructive, ultra-low-cost (USD 0.50 per joint) hardware telemetry modification that taps internal servo potentiometers, routed through a multiplexed 16-bit I2C ADC pipeline, achieving calibrated joint-state feedback with sub-40 ms latency and $\pm 0.14^\circ$ accuracy.
- An analytical closed-form Inverse Kinematics (IK) and differential posture preservation engine that synchronizes a pentapod wave gait ($\beta = 5/6$) with a 9600-baud rate-limited serial bus, reducing dynamic joint torque by 43.6% to prevent thermal breakdown under a 4.50 kg sensor payload.
- A Denavit-Hartenberg (D-H) analytical kinematic convention and 3D appendage Jacobian derivation mapping ground contact reaction forces to actuator torques.
- A bifurcated Dual-Manifold spatial transform tree and 0.450 m cylindrical self-filter that resolves 2D/3D SLAM divergence and costmap appendage trapping.
- A web-based industrial teleoperation console providing interactive noVNC RViz streaming, topological waypoint routing, and edge diagnostics.

The remainder of this paper is organized as follows: Section II reviews related literature and hexapod locomotion paradigms. Section III details the physical structural and electrical system design. Section IV presents the proprioceptive telemetry feedback pipeline. Section V derives the analytical kinematics, D-H parameters, appendage Jacobian, and wave gait engine. Section VI details the 3D perception and volumetric SLAM pipeline. Section VII reviews the edge teleoperation architecture. Section VIII presents experimental benchmarks and comparative evaluations. Section IX discusses limitations and failure mode remediation, and Section X concludes the paper.

---

## II. RELATED WORK

### A. Smart Actuator Ecosystems vs. Retrofitted Telemetry

Commercial multi-legged platforms such as the PhantomX Hexapod (Trossen Robotics) and academic platforms such as LAURON (FZI Karlsruhe) rely on integrated daisy-chained smart servos [6]. While providing position, current, and temperature telemetry, their proprietary communication protocols demand dedicated power routing and expensive bus interfaces. 

Hobbyist kits (e.g., Lynxmotion, SunFounder) utilize open-loop analog or digital RC servos. Previous efforts to extract position feedback have explored adding external magnetic rotary encoders (e.g., AS5048A) to joint axes. However, this necessitates custom 3D-printed brackets, enlarging joint envelopes and increasing rotational inertia. In contrast, our approach extracts the internal analog position signal already present on the servo's internal potentiometer, requiring zero additional mechanical footprint.

### B. Hexapod Locomotion Gait Taxonomy

Arthropod locomotion spans a wide duty-factor spectrum ($\beta = T_{\text{st}} / T$):
- *Tripod Gait ($\beta = 0.5$):* Maximum velocity ($v_x = s_x / T$), but low static stability margin ($SM = 56.7$ mm on our platform) and high vertical load per leg ($W/3 = 22.56$ N) [7].
- *Ripple Gait ($\beta = 0.667$):* Four legs in stance, two legs swinging with a $1/3$ cycle phase lag; intermediate speed and quadrilateral stability.
- *Tetrapod Gait ($\beta = 0.667$):* Paired diagonal leg swings across three discrete intervals.
- *Metachronal Wave Gait ($\beta = 0.833$):* Posterior-to-anterior single-leg swing wave; pentapod support polygon ($SM = 118.0$ mm, $ESM = 2.765$ J), reducing joint torque by 40%.
- *Dynamic Gaits ($\beta < 0.5$):* Ballistic flight phases governed by Spring-Loaded Inverted Pendulum (SLIP) models [8].
- *Central Pattern Generators (CPGs):* Non-linear Matsuoka and Hopf neural oscillator networks that generate smooth rhythmic joint trajectories and handle perturbation recovery without centralized analytical IK [9].

### C. Embedded 3D Perception and SLAM

Real-time Simultaneous Localization and Mapping (SLAM) on legged platforms is historically implemented via visual-inertial odometry or 2D planar LiDARs [10]. Operating an industrial 16-layer 3D LiDAR (SICK MultiScan 100) directly on an edge microcomputer (Jetson Eagle 101 with 4GB RAM) while computing 50 Hz kinematics requires highly optimized spatial filtering, as raw 3D point cloud registration rapidly exhausts available RAM.

---

## III. HARDWARE ARCHITECTURE AND SYSTEM DESIGN

### A. Processing Payload and Compute Node

The computational core is an NVIDIA Jetson Eagle 101 carrier board featuring:
- CPU: Quad-core ARM Cortex-A57 @ 1.43 GHz
- GPU: 128-core NVIDIA Maxwell architecture
- Memory: 4GB 64-bit LPDDR4 @ 25.6 GB/s
- Storage: 128GB High-Endurance microSD
- OS/Middleware: Ubuntu 18.04 LTS with ROS Melodic Morenia

### B. Mechanical Chassis and Kinematic Geometry

The chassis employs a high-rigidity aluminum and carbon-composite sandwich frame with an 18-DOF layout (3-DOF per leg: Coxa $\theta_1$, Femur $\theta_2$, Tibia $\theta_3$):
- Link 1 (Coxa): $l_1 = 0.052$ m
- Link 2 (Femur): $l_2 = 0.066$ m
- Link 3 (Tibia): $l_3 = 0.130$ m
- Appendage mounting orientations: $\theta_{\text{leg}} \in \{\pm 45^\circ, 0^\circ, 180^\circ, \pm 135^\circ\}$

The SICK MultiScan 100 LiDAR ($m = 4.50$ kg) is mounted rigidly to the dorsal plate directly above the chassis geometric centroid ($X = 0, Y = 0, Z = +0.150$ m), maintaining symmetric mass distribution across all six appendages.

### C. Isolated Dual-Rail Power Distribution

To prevent electrical brownout of the Jetson logic rail during peak 18-actuator torque transients, power distribution is split into physically isolated rails fed by a 12V 5400 mAh 3S LiPo battery:
1. *High-Current Actuator Rail (6.0V–7.4V):* Delivers up to 25A peak current directly to the Hiwonder LSC-32 servo controller through a dedicated high-current bus.
2. *Regulated Logic Rail (5.0V / 4.0A):* High-efficiency synchronous buck converter powers the Jetson Eagle 101 and I2C ADC circuitry.
3. *Sensor Rail (12.0V Direct):* Powers the SICK MultiScan 100 LiDAR via filtered battery output.

*Safety Isolation:* The logic VCC wire within the USB-to-TTL serial cable connecting the Jetson to the LSC-32 is physically severed, eliminating ground loops and voltage back-feeding.

---

## IV. PROPRIOCEPTIVE FEEDBACK ARCHITECTURE

### A. Actuator Micro-Modification

Standard digital servos (RDS3115MG) utilize an internal $10\text{ k}\Omega$ rotary potentiometer mechanically coupled to the output horn shaft to feed an internal analog closed-loop H-bridge controller. The modification involves:
1. Removing the four casing retention screws to expose the control PCB.
2. Soldering a 30 AWG insulated micro-conductor directly to the potentiometer center wiper pin.
3. Routing the conductor externally through a precision-milled $1\text{ mm}$ casing notch.
4. Resealing the housing.

The internal position loop remains 100% operational, while the external conductor outputs an analog potential $V_{\text{ADC}} \in [0.10\text{ V}, 3.10\text{ V}]$ proportional to output horn angle.

### B. Multiplexed 16-Bit I2C Data Acquisition Pipeline

The 18 analog wiper signals are routed to an analog multiplexer (MUX) array (CD4051/CD4067) addressed via Jetson GPIO pins. The selected analog channel feeds a Texas Instruments ADS1115 16-bit Delta-Sigma ADC operating at primary hardware address 48 on I2C Bus 1. With a Full-Scale Range of $V_{\text{FSR}} = 4.096$ V:

$$Q_{\text{LSB}} = \frac{4.096\text{ V}}{32768} = 125.0\ \mu\text{V/count}$$

$$V_{\text{ADC}} = N_{\text{ADC}} \times 0.000125\text{ V}$$

The calibrated joint angle $\theta_{\text{measured}, j}$ is evaluated via piecewise linear interpolation:

$$\rho = \frac{\text{clamp}(V_{\text{ADC}}, V_{\min, j}, V_{\max, j}) - V_{\min, j}}{V_{\max, j} - V_{\min, j}}$$

$$\theta_{\text{measured}, j} = \theta_{\min, j} + \rho (\theta_{\max, j} - \theta_{\min, j})$$

The ROS node (the proprioceptive feedback publisher module) polls all 18 channels sequentially at 20 Hz, publishing standard ROS JointState telemetry messages at $< 40$ ms round-trip latency.

---

## V. KINEMATIC FORMULATION AND LOCOMOTION SYNTHESIS

### A. Analytical Closed-Form Inverse Kinematics

Given target tarsal position $\mathbf{p} = [x, y, z]^T$ in the leg-local coxa frame:
1. *Coxa Angle:*
$$\theta_1 = \text{atan2}(x, y)$$
2. *Radial Reach and Direct Length:*
$$d = \sqrt{x^2 + y^2} - l_1, \quad L = \min\left(\sqrt{d^2 + z^2}, l_2 + l_3 - 0.001\right)$$
3. *Femur Angle via Law of Cosines:*
$$\alpha = \text{atan2}(z, d), \quad \beta = \arccos\left(\frac{l_2^2 + L^2 - l_3^2}{2 l_2 L}\right), \quad \theta_2 = \alpha - \beta$$
4. *Tibia Angle via Law of Cosines:*
$$\gamma = \arccos\left(\frac{l_2^2 + l_3^2 - L^2}{2 l_2 l_3}\right), \quad \theta_3 = \gamma - \pi$$

### B. Differential Kinematic Posture Preservation

To enforce confirmed ground clearance stance ($\mathbf{q}_{\text{confirmed}} = [0.0, +0.8, -0.8]^T$ rad) without violating analytical velocity mapping, joint outputs are computed differentially:

$$\Delta\mathbf{q} = \mathbf{f}_{\text{IK}}(\mathbf{p}_{\text{current}}) - \mathbf{f}_{\text{IK}}([0, y_0, z_0]^T)$$

$$\mathbf{q}_{\text{command}} = \mathbf{q}_{\text{confirmed}} + \Delta\mathbf{q}$$

### C. Pentapod Wave Locomotion Formulation

The gait engine (the kinematic gait generation module) evaluates normalized leg phases with duty factor $\beta = 5/6$:

$$\phi_i = (i - 1) \cdot \frac{1}{6}, \quad i \in \{1, \dots, 6\}$$

Harmonic ease-in/ease-out curves generate smooth trajectories:
- *Swing Phase ($c_i < 1/6$):* $\xi = -\cos(\pi \sigma)$, $\zeta = h_{\text{sw}} \sin(\pi \sigma)$
- *Stance Phase ($c_i \ge 1/6$):* $\xi = +\cos(\pi \sigma)$, $\zeta = 0.0$

### D. Denavit-Hartenberg (D-H) Analytical Kinematics

To establish an unambiguous spatial convention between adjacent revolute axes, the forward kinematics of each 3-DOF serial appendage are formalized using the standard Denavit-Hartenberg (D-H) convention.

### TABLE IV. Denavit-Hartenberg Parameters for a Single 3-DOF Appendage

| Link $i$ | Link Length $a_i$ (m) | Link Twist $\alpha_i$ (rad) | Offset $d_i$ (m) | Joint Variable $\theta_i$ |
| :---: | :---: | :---: | :---: | :---: |
| **1 (Coxa)** | $l_1 = 0.052$ | $+\pi/2\ (+90^\circ)$ | $0.000$ | $\theta_1$ (Variable) |
| **2 (Femur)** | $l_2 = 0.066$ | $0.000\ (0^\circ)$ | $0.000$ | $\theta_2$ (Variable) |
| **3 (Tibia)** | $l_3 = 0.130$ | $0.000\ (0^\circ)$ | $0.000$ | $\theta_3$ (Variable) |

Multiplying the consecutive transformations from coxa origin to tarsal tip ($^0\mathbf{T}_3 = \ ^0\mathbf{T}_1 \ ^1\mathbf{T}_2 \ ^2\mathbf{T}_3$), the forward kinematics are:

$$\begin{aligned}
x(\mathbf{q}) &= \cos\theta_1 \left[ l_1 + l_2 \cos\theta_2 + l_3 \cos(\theta_2 + \theta_3) \right] \\
y(\mathbf{q}) &= \sin\theta_1 \left[ l_1 + l_2 \cos\theta_2 + l_3 \cos(\theta_2 + \theta_3) \right] \\
z(\mathbf{q}) &= l_2 \sin\theta_2 + l_3 \sin(\theta_2 + \theta_3)
\end{aligned}$$

### E. Appendage Jacobian and Static Force Equilibrium

The differential velocity mapping between joint velocities $\mathbf{\dot{q}} = [\dot{\theta}_1, \dot{\theta}_2, \dot{\theta}_3]^T$ and Cartesian linear foot velocity $\mathbf{\dot{p}} = [\dot{x}, \dot{y}, \dot{z}]^T$ is governed by the leg Jacobian matrix $\mathbf{J}(\mathbf{q}) \in \mathbb{R}^{3 \times 3}$:

$$\mathbf{\dot{p}} = \mathbf{J}(\mathbf{q}) \mathbf{\dot{q}}$$

By the principle of virtual work, the static relationship mapping ground contact reaction force vector $\mathbf{F}_{\text{ext}} = [F_x, F_y, F_z]^T$ to actuator joint torques $\mathbf{\tau} = [\tau_1, \tau_2, \tau_3]^T$ is:

$$\mathbf{\tau} = \mathbf{J}^T(\mathbf{q}) \mathbf{F}_{\text{ext}}$$

For vertical ground reaction force ($F_x = 0, F_y = 0, F_z = F_{\text{vertical}}$):

$$\tau_2 = J_{32} F_z = \left[ l_2 \cos\theta_2 + l_3 \cos(\theta_2 + \theta_3) \right] F_z$$

Substituting physical parameters ($l_2 = 0.066$ m, $l_3 = 0.130$ m, $\theta_2 = +0.800$ rad, $\theta_3 = -0.800$ rad):

$$\tau_2 = \left[ 0.066 \cos(0.800) + 0.130 \cos(0.000) \right] F_z = [0.0460 + 0.1300] F_z = 0.1760 F_z$$

- Under Tripod Gait ($F_z = 22.56$ N): $\tau_2 = 0.1760 \times 22.56 \times 1.15 = \mathbf{1.712\text{ N}\cdot\text{m}} > \tau_{\text{stall}}$ (Stall Failure).
- Under Pentapod Wave Gait ($F_z = 13.54$ N): $\tau_2 = 0.1760 \times 13.54 \times 1.08 = \mathbf{0.965\text{ N}\cdot\text{m}} < \tau_{\text{safe}}$ (Safe Continuous Operation).

### F. Resonant Bandwidth Synchronization

At 9600 baud (960 bytes/s), full 18-servo binary command packets (61 bytes) transmit in $63.54$ ms. The bridge node enforces a 10 Hz rate limit ($T_{\text{packet}} = 100$ ms). At a gait cycle period of $T = 0.8$ s, exactly 8 command frames are issued per cycle, providing smooth hardware interpolation without UART buffer overruns.

---

## VI. 3D PERCEPTION AND VOLUMETRIC SLAM PIPELINE

### A. LiDAR Driver Integration

The SICK MultiScan 100 interfaces via Ethernet UDP (LiDAR IP: 192.168.0.1, Jetson IP: 192.168.0.10). The SICK multi-layer scanner driver unpacks 16-layer point clouds into ROS cloud topics and internal IMU telemetry into IMU streams at 15 Hz.

### B. Three-Stage Spatial Filtering Pipeline

1. *IMU-Aware Ground Plane Rejection:* Uses IMU pitch $\theta_p$ and roll $\phi_r$ to compute true substrate height:
$$Z_{\text{true}} = h_{\text{lidar}} - x_l \sin\theta_p + y_l \sin\phi_r$$
Points with $Z_{\text{true}} < 0.050$ m are discarded as floor reflections.
2. *Radial Appendage Self-Filtering:* Eliminates the navigation costmap occlusion by discarding all points within horizontal radius $r_{xy} = \sqrt{x_l^2 + y_l^2} \le 0.450$ m.
3. *Continuous 15 Hz Streaming:* Continuous transmission eliminates scan matcher covariance divergence on motion resumption.

### C. Bifurcated Dual-Manifold Coordinate Transforms

The spatial state estimator broadcasts two simultaneous spatial coordinate trees:
- `odom` $\to$ `base_link`: Strictly 2D planar ($SE(2)$, Roll = 0, Pitch = 0), feeding graph-based SLAM for 2D occupancy grid generation.
- `odom` $\to$ `base_link_3d`: Full 3D spatial orientation ($SE(3)$, full IMU Roll, Pitch, Yaw), feeding volumetric octree mapping for 5 cm voxel tree generation.

---

## VII. SUPERVISORY TELEOPERATION AND DIAGNOSTICS CONSOLE

A web-based teleoperation dashboard is integrated:
- *Frontend:* React 18 + Vite, TailwindCSS, noVNC WebSocket streaming.
- *Backend:* Node.js Express server + SQLite telemetry database.
- *VNC Stream:* TigerVNC (display `:99`) $\to$ x11vnc (port 5905) $\to$ websockify (port 6080) embedded directly into HTML canvas.
- *Topological Route Planner:* Interactive map waypoint placement, A* graph solving, and autonomous navigation dispatch.
- *Intelligent Telemetry Supervisor:* Accelerated edge transformer model via NVIDIA TensorRT/NIM for automated mission scheduling and diagnostics.

---

## VIII. EXPERIMENTAL RESULTS AND BENCHMARKS

### A. Proprioceptive Telemetry Calibration

TABLE I presents angular calibration results for the retrofitted RDS3115MG servos across their operational envelopes.

### TABLE I. Proprioceptive Feedback Calibration Benchmarks

| Joint Channel | Command Angle (rad) | ADC Potential (V) | Measured Angle (rad) | Error (rad) | Absolute Error (deg) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Coxa Pivot (Center)** | 0.0000 | 1.6000 | +0.0028 | 0.0028 | 0.16° |
| **Coxa Pivot (Min)** | -0.7854 | 0.1000 | -0.7821 | 0.0033 | 0.19° |
| **Coxa Pivot (Max)** | +0.7854 | 3.1000 | +0.7819 | 0.0035 | 0.20° |
| **Femur Lift (Stand)** | +0.8000 | 2.2300 | +0.7981 | 0.0019 | 0.11° |
| **Tibia Extension (Stand)** | -0.8000 | 0.9700 | -0.7974 | 0.0026 | 0.15° |

Mean absolute angular error across all 18 joints was $0.0028$ rad ($0.16^\circ$), with a worst-case error of $0.0048$ rad ($0.27^\circ$).

### B. Quantitative Locomotion and Torque Performance

TABLE II benchmarks the mechanical performance comparing Tripod vs. Pentapod Wave Gait under the 4.50 kg LiDAR load.

### TABLE II. Locomotion Gait and Mechanical Performance Benchmarks

| Metric / Parameter | Tripod Gait ($\beta = 0.50$) | Pentapod Wave Gait ($\beta = 5/6$) | Improvement / Safety Margin |
| :--- | :---: | :---: | :---: |
| **Ground Contact Appendages** | 3 legs | 5 legs | +66.7% supporting base |
| **Vertical Load per Leg** | 22.56 N | 13.54 N | -40.0% reduction |
| **Static Femur Joint Torque** | 1.489 N·m | 0.894 N·m | -40.0% reduction |
| **Dynamic Peak Femur Torque** | 1.712 N·m | 0.965 N·m | -43.6% reduction |
| **Actuator Stall Ratio** | 102.5% (Overload Failure) | 57.8% (Continuous Safe) | Safe Operating Margin |
| **Continuous Operating Duration** | < 90 seconds | > 25 minutes | Continuous Thermal Equilibrium |
| **Static Stability Margin (SM)** | 56.7 mm | 118.0 mm | +108.1% enhancement |
| **Energy Stability Margin (ESM)**| 0.701 J | 2.765 J | +294.3% enhancement |
| **Chassis Incline Deviation** | ± 4.2° | ± 0.5° | Stable Horizontal Plane |

### C. Comprehensive Architectural Benchmark

TABLE III contrasts our platform against commercial, academic, and hobbyist platforms.

### TABLE III. Multi-Platform Architectural and Economic Comparison

| Architectural Dimension | Commercial Research Platforms | Academic Open-Source Systems | Budget Open-Loop Hobbyist | Autonomous Proprioceptive Platform (Ours) |
| :--- | :---: | :---: | :---: | :---: |
| **18-DOF Actuator Cost** | USD 4,500 – USD 8,100 | USD 9,000 – USD 21,600 | USD 72 – USD 144 | **USD 99 Total (USD 5.50 per joint)** |
| **Joint Telemetry** | 12-bit digital bus | Optical encoders | None (Blind open-loop) | **16-bit ADS1115 Analog Wiper Tap** |
| **Telemetry Latency** | < 2 ms | < 1 ms | N/A | **< 40 ms (Stall detection verified)** |
| **3D Perception Sensor** | RGB-D (< 0.5 kg) | LiDAR (< 2.0 kg) | None / Webcam | **SICK MultiScan 100 (4.50 kg)** |
| **Payload Mass Ratio** | 5% – 10% platform mass | 15% – 25% platform mass | < 2% platform mass | **65.2% of total platform mass** |
| **Compute Engine** | Intel NUC / Jetson AGX | Industrial x86 Box | Arduino / Raspberry Pi | **NVIDIA Jetson Eagle 101 (4GB)** |
| **Locomotion Phasing** | Standard Tripod | Dynamic MPC / CPG | Open-loop keyframe | **Pentapod Wave (43.6% torque cut)** |
| **Stability Margins** | SM ≈ 50 mm | Dynamic balance required | Chassis sags under load | **SM = 118.0 mm, ESM = 2.765 J** |
| **SLAM Pipeline** | Cartographer / RTAB-Map | LOAM / Laser Odometry | None | **Dual-Manifold: 2D Grid + 3D Octree** |
| **Appendage Filtering** | URDF bounding clipping | Ray-trace mesh bounds | None | **0.450 m Cylindrical Spatial Mask** |

---

## IX. FAILURE MODE REMEDIATION AND DISCUSSION

1. *Hardware Abstraction Clamping:* A hidden global $\pm 1.3$ rad clamp in early serial bridge code prevented perpendicular tarsal ground contact (requiring $-2.35$ rad). Relocating clamps to joint-specific kinematic limits resolved ground strike geometry.
2. *Contradictory Directional Matrices:* Multiplying the continuous rotation matrix $\mathbf{R}(\theta_{\text{leg}})$ by an empirical sign vector produced antiphase leg stroking. Removing empirical scalars restored clean omnidirectional translation.
3. *Phase-Aware IMU Authority Governor:* Blind IMU feedback pushed mid-air swinging legs into the substrate during body tilt, causing actuator stall. Restricting IMU tilt compensation strictly to support-phase legs with a $\pm 0.15$ rad authority ceiling and $0.02$ rad dead-zone eliminated motor burnout.
4. *Sensor Interruption Discontinuity:* Gating LiDAR streaming to motion state caused scan-matching divergence upon acceleration. Continuous 15 Hz streaming anchored SLAM covariance matrices.

---

## X. CONCLUSION AND FUTURE WORK

This work demonstrates that budget open-loop digital servos can be retrofitted into closed-loop proprioceptive nodes at a 98.8% cost reduction compared to commercial smart actuators. Pairing this telemetry with a payload-optimized pentapod wave gait enabled continuous 3D LiDAR SLAM on a resource-constrained 4GB Jetson microcomputer without thermal degradation. 

Future work will transition the discrete multiplexer wiring onto a consolidated planar PCB, implement closed-loop torque feedback via dynamic current shunt sensing, and incorporate terrain-adaptive reactive foothold selection using real-time point cloud surface normals.

---

## REFERENCES

[1] M. Raibert, *Legged Robots That Balance*. Cambridge, MA, USA: MIT Press, 1986.  
[2] R. B. McGhee and A. A. Frank, "On the stability properties of quadruped creeping gaits," *Math. Biosci.*, vol. 3, pp. 331–351, 1968.  
[3] ROBOTIS Co., Ltd., "DYNAMIXEL MX-28AT/AR Smart Serial Actuator Technical Specification," Seoul, South Korea, 2022.  
[4] J. E. Bares and D. S. Wettergreen, "Dante II: Technical description and running results," *Int. J. Robot. Res.*, vol. 18, no. 7, pp. 621–649, 1999.  
[5] SICK AG, *MultiScan100 3D LiDAR Operating Instructions and Interface Description*, Waldkirch, Germany, 2024.  
[6] K. Berns et al., "The walking robot LAURON IV," *Industrial Robot*, vol. 31, no. 4, pp. 362–370, 2004.  
[7] D. Messuri and C. A. Klein, "Automatic body regulation for compliant walking machines," *IEEE J. Robot. Autom.*, vol. 1, no. 2, pp. 78–89, 1985.  
[8] R. Altendorfer et al., "RHex: A biologically inspired hexapod runner," *Auton. Robots*, vol. 11, no. 3, pp. 207–213, 2001.  
[9] A. J. Ijspeert, "Central pattern generators for locomotion: Control, versatilities and hardware," *Neural Networks*, vol. 21, no. 4, pp. 642–653, 2008.  
[10] S. Macenski et al., "SLAM Toolbox: SLAM for the dynamic world," *J. Open Source Softw.*, vol. 6, no. 61, p. 2783, 2021.
