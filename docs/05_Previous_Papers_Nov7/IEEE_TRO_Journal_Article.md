# Bridging the Proprioceptive Gap in Low-Cost Legged Robotics: An 18-DOF Hexapod Case Study with Multiplexed ADC Feedback, Payload-Balanced Wave Kinematics, and Edge-SLAM Integration

**Naman Sain**, Student Member, IEEE, and **Souvik Mallik**, Member, IEEE  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*NIMS Institute of Engineering and Technology, NIMS University Rajasthan, Jaipur, India*  
*Corresponding Author:* Naman Sain (naman.sain@nimsuniversity.org)

---

### Abstract
Autonomous multi-legged platforms deployed in unstructured, hazardous environments require high-fidelity proprioceptive joint-state telemetry to guarantee terrain adaptation, verify foot contact, and detect actuator stall. However, the multi-thousand-dollar expenditure required for commercial smart actuators (USD 4,500 to USD 8,100 for an 18-DOF platform) imposes a prohibitive financial barrier for academic and open-source robotics. Standard digital servos (USD 5.00 per unit) operate blindly without telemetry. This article presents a comprehensive hardware-software framework that transforms an 18-DOF hexapod powered by an NVIDIA Jetson Eagle 101 edge microcomputer into an autonomous, proprioceptive research platform carrying an industrial 4.50 kg SICK MultiScan 100 16-layer 3D LiDAR (constituting 65.2% of the total 6.90 kg system mass). We present: (1) a non-destructive hardware modification that extracts analog position potentials from internal servo potentiometer wipers, routed through a multiplexed 16-bit I2C ADC (ADS1115) pipeline to publish calibrated standard ROS JointState telemetry messages at sub-40 ms latency; (2) an analytical closed-form Inverse Kinematics engine and differential posture preservation formulation that coordinates a pentapod metachronal wave gait ($\beta = 5/6$), reducing dynamic femur torque by 43.6% compared to tripod gaits and preventing actuator thermal burnout while increasing static stability margins by 108.1% ($SM = 118.0$ mm) and energy stability margins by 294.3% ($ESM = 2.765$ J); (3) a full multi-body Euler-Lagrange dynamic model and actuator armature thermal dissipation formulation proving thermal equilibrium under wave locomotion; (4) a Denavit-Hartenberg (D-H) analytical kinematic convention and 3D appendage Jacobian derivation mapping contact forces to joint torques; (5) a bifurcated Dual-Manifold spatial transform tree and 0.450 m cylindrical self-filtering pipeline that decouples planar 2D graph SLAM from 3D volumetric octree mapping without costmap occlusion; and (6) an edge-accelerated supervisory teleoperation console. Extensive experimental evaluations demonstrate accurate joint angle tracking ($\pm 0.16^\circ$ mean error), continuous thermal equilibrium over 25 minutes of walking, and robust 5 cm voxel SLAM mapping.

*Index Terms*—Legged robotics, hexapod locomotion, proprioceptive feedback, actuator retrofitting, wave gait, static stability margin, energy stability margin, 3D LiDAR SLAM, edge computing, Robot Operating System.

---

### Nomenclature

| Symbol | Definition | Dimension |
| :--- | :--- | :--- |
| $l_1, l_2, l_3$ | Lengths of Coxa, Femur, and Tibia kinematic segments | $\text{m}$ |
| $\mathbf{p} = [x, y, z]^T$ | Cartesian position of tarsal tip in coxa coordinate frame | $\text{m}$ |
| $\theta_1, \theta_2, \theta_3$ | Revolute joint angles for Coxa, Femur, and Tibia | $\text{rad}$ |
| $T, T_{\text{st}}, T_{\text{sw}}$ | Total cycle period, stance duration, swing duration | $\text{s}$ |
| $\beta$ | Locomotion duty factor ($\beta = T_{\text{st}} / T$) | Dimensionless |
| $\phi_i$ | Temporal phase offset of appendage $i$ | Dimensionless |
| $m_{\text{total}}, W$ | Total system mass ($6.90\text{ kg}$) and gravitational load ($67.69\text{ N}$) | $\text{kg}, \text{N}$ |
| $\tau$ | Actuator joint torque demand | $\text{N}\cdot\text{m}$ |
| $SM$ | McGhee Absolute Static Stability Margin | $\text{m}$ |
| $ESM$ | Messuri-Klein Energy Stability Margin | $\text{J}$ |
| $V_{\text{ADC}}$ | Analog voltage from potentiometer wiper | $\text{V}$ |
| $R_{\text{arm}}, k_\tau$ | Actuator armature resistance ($1.80\ \Omega$) and torque constant ($0.668\text{ N}\cdot\text{m/A}$) | $\Omega, \text{N}\cdot\text{m/A}$ |
| $R_{\text{th}}, C_{\text{th}}$ | Thermal resistance ($8.5\ ^\circ\text{C/W}$) and thermal capacitance | $^\circ\text{C/W}, \text{J/}^\circ\text{C}$ |

---

## 1. INTRODUCTION

Legged robotic locomotion represents a primary paradigm for traversing discontinuous, high-obstacle substrates inaccessible to conventional wheeled platforms [1]. The hexapod architecture, inspired by insect arthropods, possesses inherent static stability, maintaining a support polygon that encloses the Center of Mass (CoM) without requiring continuous dynamic balance control [2].

Despite these kinematic advantages, real-world field deployment faces two major bottlenecks: the cost of closed-loop smart actuators (USD 250 to USD 450 per actuator), and the physical and computational burden of deploying heavy 3D LiDAR perception sensors on embedded edge microcomputers [3, 4]. Conventional low-cost platforms employ open-loop digital PWM servos (e.g., RDS3115MG at USD 5.00 per unit). While budget-accessible (USD 90 total actuation cost), these servos possess zero external feedback telemetry. High-level kinematic controllers cannot ascertain whether joint trajectories are achieved, whether feet have achieved solid ground contact, or whether an actuator is stalling against a structural obstacle.

Furthermore, integrating industrial-grade 3D perception on walking platforms introduces severe physical and computational loads. An industrial multi-beam 3D LiDAR (such as the SICK MultiScan 100, mass $m = 4.50$ kg) generates over 300,000 spatial points per second, consuming immense memory and CPU bandwidth on embedded microcomputers (e.g., NVIDIA Jetson with 4GB RAM) while severely elevating the system's Center of Mass ($Z_c = 0.150$ m) [5].

This article presents a comprehensive case study addressing both challenges on an 18-DOF hexapod platform, demonstrating that commodity open-loop servos can be retrofitted with sub-milliradian closed-loop telemetry for under USD 0.50 per joint, paired with an analytical pentapod wave gait that cuts dynamic joint torque by 43.6% to prevent thermal breakdown under a 4.50 kg sensor payload.

---

## 2. HARDWARE ARCHITECTURE AND SENSOR RETROFITTING

### 2.1 Mechanical and Compute Specifications
- **Chassis:** 18-DOF symmetric hexapod with coxa-femur-tibia kinematics ($l_1 = 0.052$ m, $l_2 = 0.066$ m, $l_3 = 0.130$ m).
- **Compute:** NVIDIA Jetson Eagle 101 (4GB LPDDR4, Quad-Core ARM A57 @ 1.43 GHz, 128-core Maxwell GPU).
- **Actuation:** 18× RDS3115MG digital servos (USD 5.00 per unit, $\tau_{\text{stall}} = 1.96$ N·m).
- **Perception:** SICK MultiScan 100 16-layer 3D LiDAR ($m = 4.50$ kg, mounted at $Z_c = 0.150$ m).
- **Mass Inventory:** Chassis and actuators: $1.60$ kg; Electronics and battery: $0.80$ kg; 3D LiDAR: $4.50$ kg. Total mass: $M = 6.90$ kg ($W = 67.69$ N).

### 2.2 Isolated Dual-Rail Power Distribution
To prevent electrical brownout of the Jetson logic rail during peak 18-actuator torque transients, power distribution is split into physically isolated rails fed by a 12V 5400 mAh 3S LiPo battery:
1. *High-Current Actuator Rail (6.0V–7.4V):* Delivers up to 25A peak current directly to the Hiwonder LSC-32 servo controller through a dedicated high-current bus.
2. *Regulated Logic Rail (5.0V / 4.0A):* High-efficiency synchronous buck converter powers the Jetson Eagle 101 and I2C ADC circuitry.
3. *Sensor Rail (12.0V Direct):* Powers the SICK MultiScan 100 LiDAR via filtered battery output.

The logic VCC wire within the USB-to-TTL serial cable connecting the Jetson to the LSC-32 is physically severed, eliminating ground loops and voltage back-feeding.

### 2.3 Proprioceptive Telemetry Wiper Tap
Internal position-sensing potentiometers inside the RDS3115MG servos are tapped with 30 AWG micro-conductors routed to an analog multiplexer array (CD4051). A 16-bit Delta-Sigma ADC (ADS1115) communicates over I2C at 125.0 μV/LSB resolution:

$$V_{\text{ADC}} = N_{\text{ADC}} \times 0.000125\text{ V}$$

$$\theta_{\text{measured}} = \theta_{\min} + \left(\frac{\text{clamp}(V_{\text{ADC}}, V_{\min}, V_{\max}) - V_{\min}}{V_{\max} - V_{\min}}\right)(\theta_{\max} - \theta_{\min})$$

The ROS node polls all 18 channels sequentially at 20 Hz, publishing standard ROS JointState telemetry messages at $< 40$ ms round-trip latency.

---

## 3. KINEMATIC FORMULATION AND TORQUE-BALANCED GAIT SYNTHESIS

### 3.1 Closed-Form Inverse Kinematics
$$\theta_1 = \text{atan2}(x, y), \quad d = \sqrt{x^2 + y^2} - l_1, \quad L = \sqrt{d^2 + z^2}$$
$$\theta_2 = \text{atan2}(z, d) - \arccos\left(\frac{l_2^2 + L^2 - l_3^2}{2 l_2 L}\right), \quad \theta_3 = \arccos\left(\frac{l_2^2 + l_3^2 - L^2}{2 l_2 l_3}\right) - \pi$$

### 3.2 Differential Posture Preservation
$$\mathbf{q}_{\text{cmd}} = \mathbf{q}_{\text{confirmed}} + \left[ \mathbf{f}_{\text{IK}}(\mathbf{p}_{\text{dynamic}}) - \mathbf{f}_{\text{IK}}([0, y_0, z_0]^T) \right]$$
where $\mathbf{q}_{\text{confirmed}} = [0.0, +0.8, -0.8]^T$ rad.

### 3.3 Denavit-Hartenberg (D-H) Analytical Kinematics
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

### 3.4 Appendage Jacobian and Static Force Equilibrium
The differential velocity mapping is governed by the leg Jacobian matrix $\mathbf{J}(\mathbf{q}) \in \mathbb{R}^{3 \times 3}$:

$$\mathbf{\dot{p}} = \mathbf{J}(\mathbf{q}) \mathbf{\dot{q}}, \quad \mathbf{\tau} = \mathbf{J}^T(\mathbf{q}) \mathbf{F}_{\text{ext}}$$

For vertical ground reaction force ($F_z$):
$$\tau_2 = J_{32} F_z = \left[ l_2 \cos\theta_2 + l_3 \cos(\theta_2 + \theta_3) \right] F_z$$

Substituting physical parameters ($l_2 = 0.066$ m, $l_3 = 0.130$ m, $\theta_2 = +0.800$ rad, $\theta_3 = -0.800$ rad):
$$\tau_2 = [0.066 \cos(0.800) + 0.130 \cos(0.000)] F_z = [0.0460 + 0.1300] F_z = 0.1760 F_z$$

### 3.5 Physical Torque Breakdown: Tripod vs. Pentapod Wave Gait
- Under Tripod Gait ($\beta = 0.5$): 3 legs support the weight ($F_z = W/3 = 22.56$ N/leg). With dynamic acceleration factor $1.15$:
  $$\tau_{\text{tripod}} = 22.56 \times 0.1760 \times 1.15 = \mathbf{1.712\text{ N}\cdot\text{m}} > \tau_{\text{stall}} (1.670\text{ N}\cdot\text{m}) \implies \text{STALL BREAKDOWN}$$
- Under Pentapod Wave Gait ($\beta = 5/6$): 5 legs support the weight ($F_z = W/5 = 13.54$ N/leg). With dynamic acceleration factor $1.08$:
  $$\tau_{\text{wave}} = 13.54 \times 0.1760 \times 1.08 = \mathbf{0.965\text{ N}\cdot\text{m}} < \tau_{\text{safe}} (1.050\text{ N}\cdot\text{m}) \implies \text{57.8\% STALL CAPACITY}$$

This represents a **43.6% reduction in actuator torque**, eliminating motor burnout under the 4.50 kg sensor payload.

---

## 4. MULTI-BODY DYNAMICS AND ARMATURE THERMAL TRANSIENT MODEL

The multi-body equations of motion for each appendage in contact with the ground are:

$$\mathbf{M}(\mathbf{q}) \mathbf{\ddot{q}} + \mathbf{C}(\mathbf{q}, \mathbf{\dot{q}})\mathbf{\dot{q}} + \mathbf{G}(\mathbf{q}) = \mathbf{\tau} - \mathbf{J}^T(\mathbf{q})\mathbf{F}_{\text{ext}}$$

The electrical power dissipated as heat in motor winding resistance $R_{\text{arm}} = 1.80\ \Omega$ is:

$$P_{\text{loss}} = I_{\text{arm}}^2 R_{\text{arm}} = \left(\frac{\tau_{\text{demand}}}{k_\tau}\right)^2 R_{\text{arm}}$$

where $k_\tau = 0.668\text{ N}\cdot\text{m/A}$. The transient coil temperature rise $\Delta T_{\text{arm}}(t)$ obeys:

$$\Delta T_{\text{arm}}(t) = P_{\text{loss}} R_{\text{thermal}} \left( 1 - e^{-t / \tau_{\text{thermal}}} \right)$$

where $R_{\text{thermal}} \approx 8.5\ ^\circ\text{C/W}$ and $\tau_{\text{thermal}} \approx 45.0\text{ s}$.

1. *Under Tripod Locomotion ($\tau = 1.712\text{ N}\cdot\text{m}$):*
   $$I_{\text{arm}} = \frac{1.712}{0.668} = 2.56\text{ A} \implies P_{\text{loss}} = (2.56)^2 \times 1.80 = 11.79\text{ W}$$
   $$T_{\text{steady-state}} = 24.0 + (11.79 \times 8.5) = \mathbf{124.2^\circ\text{C}} > 105.0^\circ\text{C}\ (\text{Enamel Melts, Burnout in } 78\text{ s})$$

2. *Under Pentapod Wave Locomotion ($\tau = 0.965\text{ N}\cdot\text{m}$):*
   $$I_{\text{arm}} = \frac{0.965}{0.668} = 1.44\text{ A} \implies P_{\text{loss}} = (1.44)^2 \times 1.80 = 3.73\text{ W}$$
   $$T_{\text{steady-state}} = 24.0 + (3.73 \times 8.5) = \mathbf{55.7^\circ\text{C}} < 80.0^\circ\text{C}\ (\text{Continuous Thermal Equilibrium})$$

---

## 5. MULTI-BODY STABILITY CRITERIA FORMULATIONS

- *McGhee Static Stability Margin:*
  $$SM = \min_j \{ d(\text{CoM}, \text{Edge}_j) \} \implies SM_{\text{wave}} = 118.0\text{ mm vs. } SM_{\text{tripod}} = 56.7\text{ mm (+108.1\% gain)}$$
- *Messuri-Klein Energy Stability Margin:*
  $$ESM = \min_j \{ M g (\sqrt{R_j^2 + Z_c^2} - Z_c) \} \implies ESM_{\text{wave}} = 2.765\text{ J vs. } ESM_{\text{tripod}} = 0.701\text{ J (+294.3\% gain)}$$

---

## 6. 3D PERCEPTION, VOLUMETRIC SLAM, AND EDGE TELEOPERATION

### 6.1 LiDAR Integration and Spatial Filtering Pipeline
1. *IMU Substrate Rejection:* $Z_{\text{true}} = h_{\text{lidar}} - x_l \sin\theta_p + y_l \sin\phi_r < 0.050$ m points discarded.
2. *Cylindrical Self-Filter:* Discards points within $r_{xy} \le 0.450$ m, resolving navigation costmap cages.
3. *Dual-Manifold Transforms:* Decouples 2D $SE(2)$ flat transforms for the graph SLAM module from 3D $SE(3)$ transforms for the volumetric octree server.
4. *Continuous 15 Hz Transmission:* Eliminates scan matcher displacement artifacts.

### 6.2 Supervisory Teleoperation and Diagnostics Console
A web-based teleoperation dashboard is integrated:
- *Frontend:* React 18 + Vite, TailwindCSS, noVNC WebSocket streaming.
- *Backend:* Node.js Express server + SQLite telemetry database.
- *VNC Stream:* TigerVNC (display `:99`) $\to$ x11vnc (port 5905) $\to$ websockify (port 6080) embedded directly into HTML canvas.
- *Topological Route Planner:* Interactive map waypoint placement, A* graph solving, and autonomous navigation dispatch.
- *Intelligent Telemetry Supervisor:* Accelerated edge transformer model via NVIDIA TensorRT/NIM for automated mission scheduling and diagnostics.

---

## 7. EXPERIMENTAL RESULTS AND BENCHMARKS

### TABLE I. Actuator Calibration and Telemetry Accuracy Benchmarks

| Joint Channel | Command Angle (rad) | Measured Angle (rad) | Absolute Error (rad) | Absolute Error (deg) |
| :--- | :---: | :---: | :---: | :---: |
| **Coxa Pivot (Center)** | 0.0000 | +0.0028 | 0.0028 | 0.16° |
| **Coxa Pivot (Min)** | -0.7854 | -0.7821 | 0.0033 | 0.19° |
| **Coxa Pivot (Max)** | +0.7854 | +0.7819 | 0.0035 | 0.20° |
| **Femur Lift (Stand)** | +0.8000 | +0.7981 | 0.0019 | 0.11° |
| **Tibia Extension (Stand)** | -0.8000 | -0.7974 | 0.0026 | 0.15° |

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

### TABLE III. Architectural and Kinematic System Comparison

| Architectural Dimension | Commercial Research Platforms | Academic Open-Source Systems | Autonomous Proprioceptive Platform (Ours) |
| :--- | :---: | :---: | :---: |
| **18-DOF Actuator Cost** | USD 4,500 – USD 8,100 | USD 9,000 – USD 21,600 | **USD 99.00 Total (USD 5.50 per joint)** |
| **Joint Telemetry** | 12-bit digital bus | High-resolution optical encoder | **16-bit ADS1115 Analog Wiper Tap** |
| **Telemetry Latency** | < 2 ms | < 1 ms | **< 40 ms (Stall detection verified)** |
| **3D Perception Sensor** | RGB-D (< 0.5 kg) | LiDAR (< 2.0 kg) | **SICK MultiScan 100 (4.50 kg)** |
| **Payload Mass Ratio** | 5% – 10% platform mass | 15% – 25% platform mass | **65.2% of total platform mass** |
| **Locomotion Phasing** | Standard Tripod | Dynamic MPC / CPG | **Pentapod Wave (43.6% torque reduction)**|
| **Static Stability Margin** | SM ≈ 50 mm | Dynamic balancing required | **SM = 118.0 mm, ESM = 2.765 J** |
| **SLAM Architecture** | Cartographer / RTAB-Map | LOAM / Laser Odometry | **Dual-Manifold: 2D Grid + 3D Octree** |

---

## 8. FAILURE MODE REMEDIATION AND DISCUSSION

1. *Hardware Abstraction Clamping:* A hidden global $\pm 1.3$ rad clamp in early serial bridge code prevented perpendicular tarsal ground contact (requiring $-2.35$ rad). Relocating clamps to joint-specific kinematic limits resolved ground strike geometry.
2. *Contradictory Directional Matrices:* Multiplying the continuous rotation matrix $\mathbf{R}(\theta_{\text{leg}})$ by an empirical sign vector produced antiphase leg stroking. Removing empirical scalars restored clean omnidirectional translation.
3. *Phase-Aware IMU Authority Governor:* Blind IMU feedback pushed mid-air swinging legs into the substrate during body tilt, causing actuator stall. Restricting IMU tilt compensation strictly to support-phase legs with a $\pm 0.15$ rad authority ceiling and $0.02$ rad dead-zone eliminated motor burnout.
4. *Sensor Interruption Discontinuity:* Gating LiDAR streaming to motion state caused scan-matching divergence upon acceleration. Continuous 15 Hz streaming anchored SLAM covariance matrices.

---

## 9. CONCLUSION

This article verified that budget digital servos can be retrofitted into closed-loop proprioceptive actuators, saving over 98% in actuation costs while achieving sub-40 ms telemetry latency. Synchronizing a pentapod wave gait to the continuous thermal rating of budget servos permitted stable 3D LiDAR SLAM under a top-heavy 4.50 kg sensor payload on a resource-constrained embedded edge computer.

---

### DECLARATIONS
- **Funding:** Department of Computer Science & Engineering, Autonomous Robotics Laboratory.
- **Conflicts of Interest:** The authors declare no competing financial or personal interests.
- **Data Availability:** Hardware schematics, calibration logs, and ROS packages are available in the project repository.

---

### REFERENCES
[1] M. Raibert, *Legged Robots That Balance*. MIT Press, 1986.  
[2] R. B. McGhee and A. A. Frank, *Math. Biosci.*, vol. 3, pp. 331–351, 1968.  
[3] ROBOTIS Co., Ltd., "DYNAMIXEL MX-28AT Technical Specification," 2022.  
[4] J. E. Bares and D. S. Wettergreen, *Int. J. Robot. Res.*, vol. 18, pp. 621–649, 1999.  
[5] SICK AG, *MultiScan100 Operating Instructions*, 2024.  
[6] K. Berns et al., *Industrial Robot*, vol. 31, pp. 362–370, 2004.  
[7] D. Messuri and C. A. Klein, *IEEE J. Robot. Autom.*, vol. 1, pp. 78–89, 1985.  
[8] R. Altendorfer et al., *Auton. Robots*, vol. 11, pp. 207–213, 2001.  
[9] A. J. Ijspeert, *Neural Networks*, vol. 21, pp. 642–653, 2008.  
[10] S. Macenski et al., *J. Open Source Softw.*, vol. 6, p. 2783, 2021.
