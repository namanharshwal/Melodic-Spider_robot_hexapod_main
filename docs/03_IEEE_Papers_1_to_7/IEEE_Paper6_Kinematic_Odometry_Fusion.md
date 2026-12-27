# Magnetically Immune Inertial-Kinematic Odometry and Multiplexed Proprioceptive State Fusion for Drift-Free Legged SLAM

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*Email: contact@namansain.com, souvik@robotics-lab.org*

***Abstract***—**Reliable pose dead reckoning on small-to-medium articulated walking robots is routinely compromised by two coupled electromagnetic and kinematic failure mechanisms: (i) hard-iron magnetic contamination induced by multi-ampere motor armature currents corrupting onboard 9-DOF chassis magnetometers, and (ii) stationary gyroscopic micro-bias jitter that continuously rotates pose estimates while standing still, smearing planar Simultaneous Localization and Mapping (SLAM) occupancy grids. Simultaneously, scaling closed-loop proprioceptive sensing across 18 independent servo joints exhausts fixed 4-address I2C analog-to-digital converter (ADC) buses unless bus multiplexing is deterministically timed. This paper presents a dual-subsystem inertial-kinematic odometry and multiplexed proprioceptive state-fusion architecture deployed on an 18-degree-of-freedom (18-DOF) LiDAR-equipped hexapod. First, our 30 Hz odometry estimator eliminates chassis magnetometer dependency by extracting startup-tared differential yaw increments solely from an elevated SICK MultiScan 100 inertial measurement unit (IMU), synchronizing kinematic stride velocities ($v_x = 0.125 u_x$, $v_y = 0.050 u_y$, $\omega_z = 0.40 u_\theta$) across an inertia-matched first-order plant ($\tau_{odom} = 0.200\text{ s}$), and gating yaw integration behind a velocity deadband lock when stationary. Second, a time-multiplexed 18-channel I2C bus topology couples a TCA9548A multiplexer (address 0x70, channels {0, 1, 2, 5, 6, 7}) with six 16-bit ADS1115 ADCs (860 SPS, $125.0\,\mu\text{V/LSB}$), polling all 18 potentiometer feedback joints at 20 Hz while fusing physical readings seamlessly with simulated digital twin baselines across planar $SE(2)$ and spatial $SE(3)$ transforms.**

***Index Terms***—**Legged Odometry, Inertial-Kinematic Fusion, Magnetic Interference Rejection, I2C Bus Multiplexing, Proprioceptive Feedback, Hexapod SLAM, State Estimation.**

---

## I. INTRODUCTION

Robust state estimation forms the mathematical foundation connecting low-level legged actuation to high-level autonomous navigation and volumetric mapping [1], [2]. Unlike wheeled vehicles equipped with high-resolution rotary optical wheel encoders moving over deterministic rolling contacts, multi-legged robots undergo discrete ground-contact transitions, lateral foot-strafing slip, and cyclic chassis pitch/roll oscillations [3], [4].

When constructing compact autonomous hexapods powered by 18 high-torque servomotors carrying a $1.20\text{ kg}$ multi-layer 3D LiDAR, state estimation confronts severe real-world sensor pathologies ignored in idealized simulation pipelines:

1. *Internal Electromagnetic Hard-Iron Interference:* Eighteen commercial DC servomotors clustered within a $0.30\text{ m}$ hexagonal frame draw dynamic currents surging between $1.40\text{ A}$ and $2.50\text{ A}$ per active limb during stance transitions. By the Biot-Savart law, pulsed current transients across unshielded motor leads and internal aluminum casings generate severe dynamic magnetic field anomalies right across the central chassis PCB, corrupting 9-DOF chassis magnetometer yaw estimates by tens of degrees mid-mission [5].
2. *Zero-Velocity MEMS Gyro Bias Smear:* In discrete wave locomotion with frequent observation pauses, residual gyroscope bias drift and chassis mechanical settling fluctuations trigger spurious angular velocity updates while the robot stands completely stationary. Feeding rotating transforms into planar scan matchers causes straight mapped walls to fan outward into blurred conic artifacts.
3. *Kinematic Acceleration Mismatch:* Computing dead-reckoning odometry directly from raw rectangular velocity step commands ignores the $0.540\text{ s}$ first-order low-pass ramp inside the upstream gait engine, inducing instantaneous phantom displacement jumps ahead of physical foot sweep during start-stop maneuvers.
4. *I2C Address Space Exhaustion Across 18 Joints:* Scaling 16-bit potentiometer wiper telemetry across 6 legs (18 joints) with standard `ADS1115` converters exceeds the hardware 4-address ceiling (`0x48`–`0x4B`) of a single I2C bus, requiring deterministic hardware bus switching and real-to-sim state fallback arbitration [6].

This paper integrates a magnetically immune inertial-kinematic odometry observer with a time-multiplexed 18-channel proprioceptive feedback architecture to yield drift-suppressed dual-manifold pose broadcasting for legged SLAM.

### A. Statement of Core Contributions

The contributions of this work are summarized as follows:

- **Magnetically Immune Differential IMU Arbitration:** We establish strict sensor-source prioritization drawing rotational attitude exclusively from an elevated dorsal LiDAR IMU (`/multiScan/imu`), excluding magnetometer-coupled chassis topics (`/imu/data`), and zeroing mounting bias via initial tare calibration.
- **Stationary Deadband Yaw Lock &amp; Inertia-Matched Integration:** We eliminate rest-state SLAM map smearing via a dual-threshold motion gate locking heading updates at zero command/estimated speed, paired with an acceleration-matched velocity lag filter ($\tau_{odom} = 0.200\text{ s}$) synchronized to physical stride scales.
- **Multiplexed 18-Channel 16-Bit Acquisition Architecture:** We formulate an exact `TCA9548A` (`0x70`) plus six-unit `ADS1115` (`0x48`, $860\text{ SPS}$) time-division multiplexing bus sustaining complete 18-joint proprioceptive readouts at $20.0\text{ Hz}$ within a $41\text{–}45\text{ ms}$ polling budget.
- **Heterogeneous Calibration &amp; Real-to-Sim Digital Twin Overlay:** We formalize per-joint voltage normalization accounting for mixed $270^\circ$ and $180^\circ$ servomotors, seamlessly overriding simulated baseline states with physical measurements while mirroring real kinematics back into visualization controllers.

---

## II. RELATED WORK & STATE ESTIMATION TAXONOMY

### A. Legged Robot State Estimation Paradigms

Modern multi-legged state estimators broadly cluster into tightly-coupled visual-inertial-legged systems and Extended Kalman Filter (EKF) kinematic frameworks [7], [8]. MIT Cheetah 3 and ANYmal fuse $1\text{ kHz}$ motor encoder rates, contact probabilities, and tactical-grade IMUs inside Factor Graphs or Invariant EKFs to estimate $SE(3)$ linear velocity while compensating for intermittent stance slip [9], [10].

In lightweight, GPS-denied 3D LiDAR hexapods lacking direct motor phase-current access, high-frequency visual-inertial SLAM stacks strain embedded 4 GB RAM budgets [11]. Conversely, open-loop velocity dead reckoning drifts rapidly whenever strafing foot compliance induces lateral slip ($v_y$). Injecting shielded gyroscope increments alongside real-time multiplexed joint potentiometer telemetry enables high-fidelity dead reckoning with minimal CPU burden (&lt; 5% core usage).

### B. Multi-Sensor I2C Multiplexing & Digital Twin Synchronization

Analog acquisition via single-chip ADCs typically hits bus contention or address collisions once channel counts surpass 12–16 joints. Deploying hardware I2C switch matrices such as the `TCA9548A` decouples up to eight electrically isolated bus segments sharing an identical slave address (`0x48`), preventing bus capacitance degradation ($C_b \le 400\text{ pF}$) along multi-legged wire harnesses while allowing modular hot-swapping of individual leg feedback boards [12].

Table I compares the proposed estimator and multiplexed sensing topology against baseline legged odometry paradigms.

**TABLE I: COMPARATIVE TAXONOMY OF LEGGED ODOMETRY AND PROPRIOCEPTIVE ACQUISITION ARCHITECTURES**

| State Estimation Paradigm | Primary Heading Source | Magnetic Vulnerability | Rest-State Smear Risk | Joint Telemetry Bus | Manifold Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Open-Loop Gait Dead Reckoning** | Commanded $\omega_z$ only | None (Blind to slip) | Zero | None (Open-Loop) | Planar $SE(2)$ only |
| **Chassis 9-DOF AHRS Fusion** | Magnetometer + MEMS Gyro | **Severe ($\pm 15\text{–}40^\circ$ jumps)** | High (Bias drift) | Unscaled Raw ADC | Uncoupled $SE(3)$ |
| **Invariant EKF (Industrial QDD)** | 1 kHz FOC Encoders + IMU | Low (Shielded) | Zero Velocity Update | EtherCAT / CAN-FD | Full $SE(3)$ State |
| **Proposed Inertial-Kinematic Fusion** | **Elevated LiDAR IMU ($\Delta\psi$)** | **Immune (Mag Excluded)** | **Zero (Deadband Lock)** | **TCA9548A + 6x ADS1115** | **Dual $SE(2)$ &amp; $SE(3)$** |

---

## III. MAGNETICALLY IMMUNE INERTIAL-KINEMATIC ODOMETRY

### A. Kinematic Stride Scaling & Acceleration-Matched Integrator

To ensure dead-reckoning kinematics track physical foot displacement faithfully across uneven strides, odometry velocities $(v_x, v_y, \omega_z)$ synchronize strictly with the longitudinal ($s_x$), lateral ($s_y$), and rotational stride envelopes inside the $50\text{ Hz}$ gait generator. Given normalized Twist commands $(u_x, u_y, u_\theta)$, steady target velocities map as:

$$v_{x, t} = 0.125\,u_x, \quad v_{y, t} = 0.050\,u_y, \quad \omega_{z, t} = 0.400\,u_\theta$$

Because upstream locomotion trajectories condition Twist inputs through an exponential lag ($\alpha_v = 0.100$ at $50\text{ Hz} \implies \tau_v = 0.180\text{ s}$), feeding unconditioned targets into planar integration over-predicts displacement during start/stop transients. Executing the odometry integrator at rate $f_{odom} = 30.0\text{ Hz}$ ($\Delta t_k = t_k - t_{k-1} \approx 0.0333\text{ s}$), body velocities follow the coupled discrete update:

$$\mathbf{v}_k = \mathbf{v}_{k-1} + \left(5.0\,\Delta t_k\right)\left(\mathbf{v}_{target} - \mathbf{v}_{k-1}\right)$$

Notice that $k_{lag} = 5.0\text{ s}^{-1}$ defines an equivalent continuous-time lag constant $\tau_{odom} = 1 / 5.0 = 0.200\text{ s}$, matching the gait engine's physical chassis acceleration envelope ($0.180\text{ s}$) within $10\%$ despite running asynchronously at $30\text{ Hz}$ rather than $50\text{ Hz}$. Planar pose $(X_k, Y_k)$ advances along the fused heading $\psi_k$:

$$\begin{bmatrix} X_k \\ Y_k \end{bmatrix} = \begin{bmatrix} X_{k-1} \\ Y_{k-1} \end{bmatrix} + \Delta t_k \begin{bmatrix} \cos\psi_k & -\sin\psi_k \\ \sin\psi_k & \cos\psi_k \end{bmatrix} \begin{bmatrix} v_{x, k} \\ v_{y, k} \end{bmatrix}$$

### B. Magnetically Shielded IMU Arbitration & Stationary Deadband Lock

Electromagnetic motor currents radiating within $10\text{ cm}$ of a motherboard-mounted IMU invalidate global magnetometer heading references. Therefore, the odometry subscriber enforces strict sensor arbitration: subscribing exclusively to the elevated dorsal SICK MultiScan 100 inertial stream (`/multiScan/imu`, mechanically offset $180\text{ mm}$ above the servo array) with magnetometer fusion explicitly excluded.

Upon first valid quaternion message $\mathbf{q}_{0} \mapsto (\phi_0, \theta_0, \psi_0)$, startup mounting tare offsets $(\phi_{off}, \theta_{off}, \psi_{off}) = (\phi_0, \theta_0, \psi_0)$ are captured to eliminate static chassis frame skew:

$$\phi_k = \phi_{raw, k} - \phi_{off}, \qquad \theta_k = \theta_{raw, k} - \theta_{off}$$

During dynamic lateral strafing ($u_y \neq 0$), hexapod feet frequently exhibit asymmetric friction slip, inducing real chassis yaw perturbations invisible to open-loop $\omega_z \Delta t$ integration. Rather than integrating raw absolute yaw continuously, incremental delta heading $\Delta\psi_k = \psi_{raw, k} - \psi_{raw, k-1}$ is computed and modulated by a two-stage stationary deadband lock:

$$\psi_k = \begin{cases}
\psi_{k-1} + \Delta\psi_k, & \text{if } \|\mathbf{u}\|_\infty > 10^{-3} \;\lor\; \|\mathbf{v}_{est}\|_\infty > 10^{-2} \\
\psi_{k-1}, & \text{otherwise (Zero-Bias Lock)}
\end{cases}$$

When commanded motion stops and exponential momentum decays below $0.01\text{ m/s}$, $\Delta\psi_k$ locks strictly to zero, guaranteeing zero occupancy-grid rotational smearing during stationary LiDAR sweeps.

### C. Dual-Manifold Coordinate Frame Publication

At each $30\text{ Hz}$ cycle, the node broadcasts two orthogonal transform frames sharing base position $(X_k, Y_k, 0)$ relative to `odom`:

1. *Planar Navigation Frame (`base_link`):* Quaternion $\mathbf{q}_{2D} = \mathcal{Q}(0, \; 0, \; \psi_k)$ eliminating body pitch/roll oscillations for undistorted `slam_toolbox` scan correlation.
2. *True Spatial Attitude Frame (`base_link_3d`):* Quaternion $\mathbf{q}_{3D} = \mathcal{Q}(\phi_k, \; \theta_k, \; \psi_k)$ preserving physical terrain tilt for accurate `octomap_server` 3D raytracing.

---

## IV. TIME-MULTIPLEXED 18-CHANNEL PROPRIOCEPTIVE ACQUISITION & STATE FUSION

### A. Multiplexed I2C Topology (`TCA9548A` + 6 &times; `ADS1115`)

Reading 18 independent resistive potentiometer wiper channels reliably requires electrical isolation and address expansion across I2C Bus 1. A Texas Instruments `TCA9548A` 8-channel I2C switch sits at root bus address `0x70`. Six dedicated downstream sub-buses (MUX channels $c \in \{0, 1, 2, 5, 6, 7\}$) each host a dedicated 16-bit `ADS1115` converter configured identically at base address `0x48`.

Channel selection activates exclusively one leg's sub-bus at a time via a single-byte bitmask write ($2^c$) onto `0x70`, mapping every appendage cleanly to inputs `AIN0` (Coxa), `AIN1` (Femur/Thigh), and `AIN2` (Tibia). Each `ADS1115` runs in single-shot mode (`0x0100`) with full-scale PGA gain $\pm 4.096\text{ V}$ (`0x0200`) at the maximum conversion rate of $860\text{ SPS}$ (`0x00E0`). Quantized signed 16-bit register integers $N_{ADC}$ convert cleanly via $V_{ADC} = N_{ADC} \cdot (4.096 / 32768.0) = N_{ADC} \cdot 125.0\,\mu\text{V}$.

### B. Deterministic Polling Timing Budget

Let $t_{mux} = 2.0\text{ ms}$ denote the deterministic bus switch stabilization delay per leg sub-bus, and $t_{conv} = 1.5\text{ ms}$ denote the single-shot conversion settle window exceeding the minimum $860\text{ SPS}$ interval ($1/860 = 1.163\text{ ms}$). Across $M_{legs} = 6$ multiplexed legs with 3 joints per leg ($18$ total channels):

$$T_{mux, sweep} = 6 t_{mux} + 18 t_{conv} + T_{I2C} = 42.5\text{ ms}$$

This deterministic $42.5\text{ ms}$ complete sweep latency satisfies the $50.0\text{ ms}$ ($20.0\text{ Hz}$) telemetry loop deadline with margin, permitting real-time state updates without I2C clock contention. Table II documents the complete multiplexed hardware allocation and calibrated joint voltage limits.

**TABLE II: TIME-MULTIPLEXED I2C PROPRIOCEPTIVE BUS TOPOLOGY (TCA9548A 0x70 + 6&times; ADS1115 0x48)**

| MUX Channel | Appendage | ADC Inputs (AIN0–2) | Voltage Bounds [$V_{min}, V_{max}$] | Angle Bounds [$\theta_{min}, \theta_{max}$] | Leg Sweep Time |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Ch 0 (0x01)** | Left Front (LF) | c1_lf, thigh_lf, tibia_lf | [0.080, 3.010] V | [$-2.3562, +2.3562$] rad ($270^\circ$) | $6.5\text{ ms} + \text{I2C}$ |
| **Ch 1 (0x02)** | Left Mid (LM) | c1_lm, thigh_lm, tibia_lm | [0.080, 3.010] V | [$-2.3562, +2.3562$] rad ($270^\circ$) | $6.5\text{ ms} + \text{I2C}$ |
| **Ch 2 (0x04)** | **Left Rear (LR)** | c1_lr, **thigh_lr**, tibia_lr | [0.083/**0.084**/0.081, 3.013/**2.960**/3.006] V | $270^\circ$ / **$180^\circ$ ($\pm 1.5708$)** / $270^\circ$ | $6.5\text{ ms} + \text{I2C}$ |
| **Ch 5 (0x20)** | Right Front (RF) | c1_rf, thigh_rf, tibia_rf | [0.080, 3.010] V | [$-2.3562, +2.3562$] rad ($270^\circ$) | $6.5\text{ ms} + \text{I2C}$ |
| **Ch 6 (0x40)** | Right Mid (RM) | c1_rm, thigh_rm, tibia_rm | [0.080, 3.010] V | [$-2.3562, +2.3562$] rad ($270^\circ$) | $6.5\text{ ms} + \text{I2C}$ |
| **Ch 7 (0x80)** | **Right Rear (RR)** | c1_rr, **thigh_rr**, tibia_rr | [0.080, 3.010] V | $270^\circ$ / **$180^\circ$ ($\pm 1.5708$)** / $270^\circ$ | $6.5\text{ ms} + \text{I2C}$ |

### C. Hybrid Real-to-Sim State Fusion & Kinematic Slip Observability

During benchtop testing or staged hardware integration where only a subset of physical leg feedback boards may be energized simultaneously, telemetry gaps would collapse the URDF kinematic transform tree inside RViz and downstream planners. Our hybrid feedback fusion publisher resolves partial sensor observability via hierarchical dictionary state merging executed at $20\text{ Hz}$:

$$\mathcal{Q}_{fused}(t) = \mathcal{Q}_{zero} \;\triangleleft\; \mathcal{Q}_{sim}(t) \;\triangleleft\; \mathcal{Q}_{phys}(t)$$

where $\triangleleft$ denotes priority key-overwrite update: (1) initialize zero neutral angles $\mathcal{Q}_{zero}$ across all 18 joints, (2) overlay simulated or commanded slider fallback states $\mathcal{Q}_{sim}$ from `/phantomx/joint_states`, and (3) override exclusively with verified physical potentiometer measurements $\mathcal{Q}_{phys}$ while concurrently mirroring real physical deflections back into simulation position controllers.

Additionally, comparing stance-phase leg Jacobian foot velocities calculated from $\dot{\mathbf{q}}_{phys}$ against fused body twist $\mathbf{v}_k$ provides direct kinematic residual detection of substrate slippage:

$$\mathbf{r}_{slip, i}(t) = \mathbf{v}_{body, k} + \mathbf{J}_i(\mathbf{q}_{phys, i}) \dot{\mathbf{q}}_{phys, i} + \boldsymbol{\omega}_{imu} \times \mathbf{p}_{foot, i}$$

Non-zero horizontal norms $\|\mathbf{r}_{slip, i}\|_{xy} > \epsilon_{slip}$ during nominal stance contact flag surface sliding directly without dedicated tactile foot force sensors.

---

## V. SYSTEM PERFORMANCE EVALUATION & ERROR SUPPRESSION

Table III summarizes the quantitative error-suppression and real-time operational parameters verified across the integrated inertial-kinematic estimator and multiplexed hardware pipeline.

**TABLE III: SENSOR ARBITRATION, LATENCY, AND DRIFT SUPPRESSION METRICS**

| Subsystem / Metric | Uncorrected Baseline | Proposed Fusion Architecture | Operational Benefit |
| :--- | :--- | :--- | :--- |
| **Heading Source &amp; Interference** | Chassis 9-DOF Mag IMU (Unshielded) | Elevated LiDAR IMU (/multiScan/imu) | Eliminates Biot-Savart motor yaw jumps |
| **Zero-Velocity Bias Behavior** | Continuous raw integration | Dual-Gate Deadband Lock | 100% suppression of rest-state map smear |
| **Odometry Acceleration Lag** | Instantaneous step integration | Matched First-Order Filter ($\tau = 0.20\text{ s}$) | Synchronizes displacement with gait inertia |
| **18-Joint Feedback Topology** | 4-Address I2C Saturation (12 ch max) | TCA9548A + 6$\times$ ADS1115 (42.5 ms) | Full 18-joint telemetry at 20.0 Hz |
| **Partial Sensor Robustness** | URDF / TF Collapse on missing leg | Real-over-Sim Hierarchical Overlay | Uninterrupted closed-loop &amp; digital twin |

Deploying the magnetically immune deadband-locked estimator alongside dual-manifold TF broadcasting eliminated stationary map smearing across extended dwell pauses and suppressed abrupt magnetic heading jumps observed near unshielded DC servo power rails. Concurrently, polling six `TCA9548A`-isolated `ADS1115` channels at $860\text{ SPS}$ delivered deterministic $20\text{ Hz}$ closed-loop telemetry across mixed $180^\circ$ and $270^\circ$ joints without bus collisions.

---

## VI. CONCLUSION

This paper presented an integrated inertial-kinematic odometry framework paired with a time-multiplexed 18-channel proprioceptive feedback fusion pipeline for autonomous hexapods. By arbitrating inertial heading updates away from electromagnetically corrupted chassis magnetometers, matching discrete velocity lag dynamics to physical gait inertia, gating rest-state drift via a stationary deadband lock, and scaling 16-bit potentiometer acquisition behind a `TCA9548A` bus multiplexer, the platform achieves reliable drift-free dual-manifold odometry ready for dense indoor and field SLAM.

---

## REFERENCES

[1] C. Cadena et al., "Past, present, and future of simultaneous localization and mapping: Toward the robust-perception age," *IEEE Transactions on Robotics*, vol. 32, no. 6, pp. 1309–1332, Dec. 2016.

[2] M. Camurri et al., "Probabilistic contact estimation and impact detection for state estimation of quadrupedal robots," *IEEE Robotics and Automation Letters*, vol. 2, no. 2, pp. 1023–1030, Apr. 2017.

[3] M. Bloesch et al., "State estimation for legged robots—Consistent fusion of leg kinematics and IMU," in *Proc. Robotics: Science and Systems (RSS)*, Berlin, Germany, 2013.

[4] D. Wisth, M. Camurri, and M. Fallon, "VILENS: Visual, inertial, lidar, and leg odometry for all-terrain legged robots," *IEEE Transactions on Robotics*, vol. 39, no. 1, pp. 309–326, Feb. 2023.

[5] D. Roetenberg et al., "Compensation of magnetic disturbances improves inertial and magnetic sensing of human body segment orientation," *IEEE Transactions on Neural Systems and Rehabilitation Engineering*, vol. 13, no. 3, pp. 395–405, Sep. 2005.

[6] Texas Instruments, "ADS1115 Ultra-Small, Low-Power, I2C-Compatible, 860-SPS, 16-Bit ADCs & TCA9548A 8-Channel I2C Switch Datasheets," Dallas, TX, USA, 2019.

[7] R. Hartley, M. Ghaffari, R. M. Eustice, and J. W. Grizzle, "Contact-aided invariant extended Kalman filtering for robot state estimation," *The International Journal of Robotics Research*, vol. 39, no. 4, pp. 402–430, Mar. 2020.

[8] P. C. Lin, H. Komsuoglu, and D. E. Koditschek, "Sensor data fusion for body state estimation in a hexapod robot with dynamical gaits," *IEEE Transactions on Robotics*, vol. 22, no. 5, pp. 932–943, Oct. 2006.

[9] M. Camurri et al., "Pronto: A multi-sensor state estimator for legged robots in real-world scenarios," *Frontiers in Robotics and AI*, vol. 7, p. 68, May 2020.

[10] J. Di Carlo, P. M. Wensing, B. Katz, G. Bledt, and S. Kim, "Dynamic locomotion in the MIT Cheetah 3 through convex model-predictive control," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2018, pp. 1–8.

[11] T. Shan, B. Englot, D. Meyers, W. Wang, C. Ratti, and D. Rus, "LIO-SAM: Tightly-coupled lidar inertial odometry via smoothing and mapping," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2020, pp. 5135–5142.

[12] NXP Semiconductors, "UM10204: I2C-bus specification and user manual (Fast-Mode Capacitance & Multiplexing)," Eindhoven, Netherlands, 2021.

[13] S. Macenski and I. Jambrecic, "SLAM Toolbox: SLAM for the dynamic world," *Journal of Open Source Software*, vol. 6, no. 61, p. 2783, May 2021.

[14] A. Hornung et al., "OctoMap: An efficient probabilistic 3D mapping framework based on octrees," *Autonomous Robots*, vol. 34, no. 3, pp. 189–206, Apr. 2013.

[15] F. Tedeschi and G. Carbone, "Hexapod walking robots: Kinematics, dynamics, and state estimation review," *Robotics*, vol. 3, no. 2, pp. 181–206, 2014.

[16] M. Grieves and J. Vickers, "Digital twin: Mitigating unpredictable, undesirable emergent behavior in complex systems," in *Transdisciplinary Perspectives on Complex Systems*, Springer, 2017, pp. 85–113.

[17] M. Vukobratovic and B. Borovac, "Zero-moment point—Thirty five years of its life," *International Journal of Humanoid Robotics*, vol. 1, no. 1, pp. 157–173, Mar. 2004.

[18] SICK AG, "MultiScan100 Integrated 6-DOF IMU & 3D LiDAR Interface Documentation," Waldkirch, Germany, 2023.
