# Zero-Jerk Hermite Trajectory Generation and Differential Kinematic Posture Preservation for Vibration-Sensitive Heavy-Payload Hexapods

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*Email: contact@namansain.com, souvik@robotics-lab.org*

***Abstract***—**Deploying precision optical and inertial payloads atop a multi-legged walking chassis heightens structural sensitivity to impulsive actuation discontinuities, ground-strike shocks, and algorithmic reference mismatches. In standard 18-degree-of-freedom (18-DOF) hexapods, analytical Inverse Kinematics (IK) anchored to canonical horizontal Denavit-Hartenberg frames yields an excessively low crouching posture ($\theta_2 \approx 0.0\text{ rad}$, $\theta_3 \approx -1.57\text{ rad}$), whereas inserting arbitrary static joint offsets corrupts the local manipulator Jacobian and distorts omnidirectional foot tracking. Furthermore, abrupt startup liftoffs, manual teleoperation velocity steps, and stance-phase rotational dragging excite damped mechanical oscillations across compliant brackets, corrupting dorsal 3D LiDAR point clouds and overloading servo gear trains. This paper introduces a unified trajectory conditioning and kinematic posture-preservation architecture. First, we formulate Differential Kinematic Posture Preservation via dual parallel IK evaluation at 50 Hz, anchoring the chassis at a calibrated elevated equilibrium ($\mathbf{q}_{confirmed} = \left[0.000, +0.800, -0.800\right]^T\text{ rad}$) while proving strict local Jacobian invariance during active omnidirectional stepping. Second, we synthesize a three-stage initialization and termination state machine (FSM) using smooth Hermite boundary-value polynomials over a 2.0 s deployment ramp, analyzing the continuous jerk superiority of quintic Hermite trajectories ($s_5$) versus cubic smoothstep profiles ($s_3$). Third, we cascade a discrete-time first-order exponential velocity conditioner ($\alpha_v = 0.100$, time constant $\tau_v = 0.180\text{ s}$, settling time $t_{95\%} = 0.540\text{ s}$) with a secondary joint-space micro-jerk filter ($\alpha_q = 0.500$) and phase-aware rotational foot lift ($-0.015\text{ m}$) to eliminate stance torsion.**

***Index Terms***—**Trajectory Generation, Hermite Smoothstep, Hexapod Robotics, Differential Kinematics, Vibration Suppression, Discrete-Time Filtering, Finite State Machine.**

---

## I. INTRODUCTION

Precision autonomous navigation in legged robots depends critically on minimizing self-induced mechanical vibrations transmitted from articulated limbs into dorsal perception sensors [1], [2]. While heavy-payload quadrupeds leverage hydraulic accumulators or compliant series-elastic actuation to damp ground-impact impulses [3], [4], compact hexapod platforms actuated by rigid position-controlled servomotors transmit step discontinuities in joint velocity directly into the structural chassis frame [5].

On our 18-DOF hexapod platform—which carries an elevated SICK MultiScan 100 16-layer 3D LiDAR and an embedded NVIDIA Jetson Eagle 101 computer (4.50 kg operational mass)—high-frequency actuation chatter degrades both electro-mechanical durability and simultaneous localization and mapping (SLAM) accuracy. Four coupled motion-generation anomalies commonly compromise practical hexapod controllers:

1. *The Canonical IK-Posture Conflict:* Solving exact analytical inverse kinematics relative to horizontal coxa axes for the nominal stance coordinate $\mathbf{p}_0 = \left[0.000, 0.120, 0.120\right]^T\text{ m}$ yields $\theta_2 \approx 0.0\text{ rad}$ and $\theta_3 \approx -1.57\text{ rad}$. Although geometrically exact, physical chassis spline offsets and ventral belly clearance require an elevated resting stance of $\mathbf{q}_{confirmed} = \left[0.000, +0.800, -0.800\right]^T\text{ rad}$. Naively clamping or overwriting the IK output severs the differential relationship between body twist commands and foot displacement.
2. *Startup and Shutdown Impact Impulses:* Energizing servomotors directly into the standing configuration exerts instantaneous step torques against gravity ($44.13\text{ N}$), launching the chassis violently upward and slamming limbs onto the substrate upon interrupt teardown.
3. *Command Quantization and Teleoperation Jerk:* Step inputs emitted by digital keyboards or wireless joysticks impose infinite theoretical acceleration spikes ($\dot{v} \rightarrow \infty$) on coxa gear teeth, exciting lightly damped torsional structural modes across the LiDAR mast [6].
4. *Stance-Phase Rotational Tarsal Drag:* During in-place yaw turning maneuvers, lateral sweep trajectories across opposing hexapod legs induce slight geometric chord height shortening; without continuous phase-aware vertical compensation, stance feet drag against high-friction floor surfaces and destabilize body yaw [7].

This paper establishes a systematic, analytically verified motion-conditioning framework resolving each anomaly cleanly within a deterministic $50\text{ Hz}$ real-time loop.

### A. Summary of Contributions

The primary contributions of this paper are:

- **Differential Kinematic Posture Preservation:** We formulate a dual-evaluation IK delta-mapping law $\mathbf{q}_{cmd} = \mathbf{q}_{confirmed} + (\mathbf{f}_{IK}(\mathbf{p}_{dyn}) - \mathbf{f}_{IK}(\mathbf{p}_{nom}))$, proving exact equilibrium stability at standstill alongside invariant first-order Cartesian Jacobian tracking across arbitrary omnidirectional trajectories.
- **Boundary-Value Smoothstep Lifecycle State Machine:** We formulate zero-velocity cubic ($s_3$) and zero-acceleration/zero-jerk quintic ($s_5$) Hermite ramps spanning initialization ($5.0\text{ s}$ zero-hold, $2.0\text{ s}$ deploy) and interrupt-triggered controlled landing.
- **Cascaded Discrete-Time Exponential Conditioning:** We derive closed-form $z$-domain poles, equivalent continuous time constants ($\tau_v = 0.180\text{ s}$), $-3\text{ dB}$ attenuation frequencies ($0.884\text{ Hz}$), and $95\%$ settling bounds ($0.540\text{ s}$) eliminating joystick step chatter and IK discretization ripples.
- **Phase-Aware Rotational Drag Relief &amp; Spatial Projection:** We integrate coxa-frame rotation matrices with sinusoidal stance-lift compensation to decouple forward, strafing, and yaw motions cleanly across heterogeneous leg mounting angles.

---

## II. RELATED WORK & MOTION CONDITIONING TAXONOMY

### A. Kinematic Posture Anchoring in Legged Robots

In articulated walking mechanisms, kinematic workspace shaping balances joint torque margins, structural foot clearance, and avoidance of knee-extension singularities [8], [9]. Virtual Model Control and Whole-Body Control (WBC) resolve posture objectives alongside task-space foot trajectories via hierarchical null-space projections or quadratic programming [10]. For position-controlled hexapods lacking torque feedback loops, however, computationally heavy QP solvers are unnecessary if workspace offsets can be decoupled algebraically in differential joint space prior to PWM dispatch.

### B. Minimum-Jerk Splines and Input Shaping

Flash and Hogan [11] established minimum-jerk polynomial trajectories (quintic degree-5 curves) as the variational optimum minimizing peak rate of change of acceleration across anatomical point-to-point motion. In industrial manipulators and crane payloads, input shaping and low-pass command filtering attenuate residual structural vibration by avoiding excitation frequencies matching structural eigenmodes [12], [13]. Adapting Hermite smoothstep interpolation to startup/shutdown hexapod state transitions prevents impact bounce during ground seating.

Table I classifies conventional legged trajectory startup/conditioning methods against the differential Hermite and exponential pipeline implemented in this work.

**TABLE I: ANALYTICAL KINEMATICS AND BOUNDARY CONTINUITY TAXONOMY ACROSS MOTION PROFILES**

| Trajectory Profile Family | Continuity Class | Boundary Slope $s'(0), s'(1)$ | Boundary Curvature $s''(0), s''(1)$ | Max Accel ($T_d = 2.0\text{ s}$) | Mechanical &amp; Optical Impact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Unconditioned Step Input** | Discontinuous ($C^{-1}$) | Impulsive ($\infty$) | Doublet ($\infty$) | Unbounded | Gear shear &amp; tip-over |
| **Linear / Trapezoidal Ramp** | Position Cont. ($C^0$) | Non-zero step ($1/T_d$) | Dirac impulse at corners | Impulsive corners | Excites LiDAR mast ringing |
| **Cubic Hermite Smoothstep ($s_3$)** | Velocity Cont. ($C^1$) | **0.00, 0.00 (Smooth)** | Jump ($\pm 6/T_d^2 = \pm 1.50\text{ s}^{-2}$) | $1.500\text{ s}^{-2}$ | Smooth velocity startup |
| **Quintic Hermite Smoothstep ($s_5$)** | **Accel Cont. ($C^2$)** | **0.00, 0.00 (Smooth)** | **0.00, 0.00 (Zero Impulse)** | **$1.443\text{ s}^{-2}$** | **Zero boundary shock impulse** |

---

## III. DIFFERENTIAL KINEMATIC POSTURE PRESERVATION

### A. Global-to-Local Planar Projection and Stance Drag Relief

Six articulated legs mount symmetrically around the hexapod body perimeter at body-relative azimuthal angles $\theta_{leg, i} \in \{45^\circ, 0^\circ, -45^\circ, 135^\circ, 180^\circ, 225^\circ\}$ for `{rf, rm, rr, lf, lm, lr}` respectively. Let $\sigma_i(t) \in \left[0, 1\right)$ denote the normalized cycle phase of leg $i$ under duty factor $\beta = 5/6$ (stance duration fraction $5/6$, swing fraction $1/6$, cycle period $T = 0.80\text{ s}$ nominal).

During the swing sub-cycle ($\tau_{sw} \in [0, 1]$) and stance sub-cycle ($\tau_{st} \in [0, 1]$), normalized longitudinal sweep and vertical foot elevation follow cosine-sine ease-in/ease-out trajectories:

$$\text{sweep}_i = \begin{cases}
-\cos(\pi \tau_{sw}), & \text{if } i \in \text{Swing} \\
+\cos(\pi \tau_{st}), & \text{if } i \in \text{Stance}
\end{cases}$$

$$z_{lift, i} = \begin{cases}
h_{sw} \sin(\pi \tau_{sw}), & \text{if } i \in \text{Swing} \\
0, & \text{if } i \in \text{Stance}
\end{cases}$$

where $h_{sw} = 0.040\text{ m}$. Global commanded body displacements $(dx, dy) = (\text{sweep}_i \cdot (-v_y s_y), \; \text{sweep}_i \cdot (v_x s_x))$ with stride scales $s_x = 0.050\text{ m}$ and $s_y = 0.020\text{ m}$ project into leg $i$'s local coxa frame via planar rotation $\mathbf{R}(\theta_{leg, i})$ plus tangential turning arc offset ($\text{sweep}_i \cdot v_t s_t$, where $s_t = 0.040\text{ m}$):

$$x_{local, i} = -dx\sin\theta_{leg, i} + dy\cos\theta_{leg, i} + \text{sweep}_i\, v_t s_t$$

$$y_{local, i} = dx\cos\theta_{leg, i} + dy\sin\theta_{leg, i} + y_0$$

Crucially, during stance propulsion under active yaw commands ($\left|v_t\right| > 0$), minor vertical compliance relief is injected:

$$z_{local, i} = z_0 - z_{lift, i} - \mathbb{I}_{stance} \cdot \left|v_t\right| \cdot \left|\text{sweep}_i\right| \cdot \delta_{turn}$$

with nominal footprint $y_0 = 0.120\text{ m}$, $z_0 = 0.120\text{ m}$, and $\delta_{turn} = 0.015\text{ m}$. This $15\text{ mm}$ stance drag relief unloads torsional twisting shear on stance tarsi during aggressive yaw turns.

### B. Dual-IK Differential Offset Mapping & Jacobian Invariance

Let $\mathbf{f}_{IK}(\mathbf{p}) : \mathbb{R}^3 \rightarrow \mathbb{R}^3$ denote the closed-form Law of Cosines analytical IK mapping resolving coxa, femur, and tibia angles ($q_1, q_2, q_3$) for link lengths $l_1 = 0.054\text{ m}$, $l_2 = 0.066\text{ m}$, and $l_3 = 0.120\text{ m}$. At every $50\text{ Hz}$ iteration, two parallel IK evaluations are executed:

$$\mathbf{q}_{dyn} = \mathbf{f}_{IK}\left(\mathbf{p}_{local, i}(t)\right), \qquad \mathbf{q}_{nom} = \mathbf{f}_{IK}\left(\left[0.000, \; y_0, \; z_0\right]^T\right)$$

The differential joint displacement vector $\Delta\mathbf{q}_i = \mathbf{q}_{dyn} - \mathbf{q}_{nom}$ is anchored onto the physical elevated stance posture $\mathbf{q}_{confirmed} = \left[0.000, +0.800, -0.800\right]^T\text{ rad}$:

$$\mathbf{q}_{cmd, i}(t) = \mathbf{q}_{confirmed} + \mathbf{f}_{IK}\left(\mathbf{p}_{local, i}(t)\right) - \mathbf{f}_{IK}\left(\mathbf{p}_0\right)$$

Two fundamental invariants hold identically:

1. *Exact Equilibrium Preservation:* Whenever commanded twists vanish ($\mathbf{v} = \mathbf{0}$), $\mathbf{p}_{local, i} \equiv \mathbf{p}_0 \implies \Delta\mathbf{q}_i = \mathbf{0} \implies \mathbf{q}_{cmd, i} \equiv \mathbf{q}_{confirmed}$, completely eliminating zero-velocity postural creep.
2. *First-Order Jacobian Tracking Invariance:* Differentiating with respect to foot position yields:

$$\frac{\partial \mathbf{q}_{cmd, i}}{\partial \mathbf{p}_{local, i}} = \mathbf{0} + \frac{\partial \mathbf{f}_{IK}(\mathbf{p}_{local, i})}{\partial \mathbf{p}_{local, i}} - \mathbf{0} = \mathbf{J}_i^{-1}(\mathbf{p}_{local, i})$$

confirming exact local differential velocity faithfulness despite arbitrary empirical posture elevation.

---

## IV. HERMITE BOUNDARY-VALUE LIFECYCLE STATE MACHINE

### A. Three-Stage Initialization and Controlled Landing FSM

To protect servomotor gear trains and prevent tip-over impulses when lifting the $4.50\text{ kg}$ top-heavy platform (design payload margin up to $6.90\text{ kg}$) from resting contact on its ventral belly plate, locomotion execution is governed by a deterministic three-state lifecycle FSM:

- **State 1 — Zero-Hold Stabilization ($0.0\text{ s} \le t < 5.0\text{ s}$):** All 18 joints hold flat neutral angles ($\mathbf{q} = \mathbf{0}$) while controller serial framing initializes and UART buffers flush.
- **State 2 — Smooth Deployment Ramp ($5.0\text{ s} \le t < 7.0\text{ s}$):** Normalized progression parameter $p(t) = \operatorname{clamp}\left((t - 5.0)/2.0, \; 0.0, \; 1.0\right)$ drives joint trajectories smoothly toward steady standing targets via scalar smoothstep envelope $s(p)$:

$$\mathbf{q}_{deploy}(t) = \mathbf{q}_{stand} \cdot s(p(t))$$

- **State 3 — Active Gait Execution &amp; Controlled Descent ($t \ge 7.0\text{ s}$):** Transitions smoothly into $50\text{ Hz}$ wave locomotion. Upon system interrupt (`SIGINT`), a mirror $2.0\text{ s}$ controlled descent lowers the chassis along $\mathbf{q}_{shut}(t) = \mathbf{q}_{curr} \cdot (1.0 - s(p_{shut}(t)))$ back to $\mathbf{0}$ prior to torque release.

### B. Analytical Cubic vs. Quintic Smoothstep Extremal Comparison

Let $\tau \in [0, 1]$ parameterize normalized ramp duration $T_d = 2.0\text{ s}$. The cubic Hermite interpolant $s_3(\tau) = 3\tau^2 - 2\tau^3$ guarantees zero boundary velocities ($s'_3(0) = s'_3(1) = 0$) with derivatives:

$$s'_3(\tau) = 6\tau(1-\tau), \quad s''_3(\tau) = 6(1 - 2\tau), \quad s'''_3(\tau) = -12$$

While compact, $s_3(\tau)$ exhibits finite acceleration jumps at ramp onset ($\tau = 0$) and termination ($\tau = 1$), with $\left|s''_3(0)\right| = 6/T_d^2 = 1.500\text{ s}^{-2}$, producing step-jerk impulses.

By elevating to the degree-5 Quintic Hermite polynomial $s_5(\tau) = 6\tau^5 - 15\tau^4 + 10\tau^3$:

$$s'_5(\tau) = 30\tau^2\left(1-\tau\right)^2, \quad s''_5(\tau) = 60\tau(1-\tau)(1-2\tau)$$

$$s'''_5(\tau) = 60(1 - 6\tau + 6\tau^2)$$

Both velocity and acceleration strictly vanish at both trajectory boundaries: $s_5(0)=s'_5(0)=s''_5(0)=0$ and $s_5(1)=1, s'_5(1)=s''_5(1)=0$. Finding the interior acceleration extremum via $s'''_5(\tau_p) = 0 \implies \tau_p = \frac{1}{2} \pm \frac{1}{2\sqrt{3}}$ gives peak normalized acceleration $\left|s''_5(\tau_p)\right| = \frac{10}{\sqrt{3}} \approx 5.774 \implies 1.443\text{ s}^{-2}$ over $T_d = 2.0\text{ s}$, lower than $s_3$ while achieving complete boundary shock elimination.

---

## V. CASCADED EXPONENTIAL FILTERING & Z-DOMAIN DYNAMICS

### A. Primary Velocity Command Conditioner ($50\text{ Hz}$)

Step transitions in discrete teleoperation velocity commands $(v_{x, target}, v_{y, target}, v_{t, target})$ pass through a causal first-order Infinite Impulse Response (IIR) exponential smoothing filter executing at $f_s = 50.0\text{ Hz}$ ($\Delta t = 0.020\text{ s}$):

$$v[k] = v[k-1] + \alpha_v \left(v_{target}[k] - v[k-1]\right), \qquad \alpha_v = 0.100$$

Applying the unilateral $\mathcal{Z}$-transform yields the discrete transfer function:

$$H_v(z) = \frac{V(z)}{V_{target}(z)} = \frac{\alpha_v}{1 - (1 - \alpha_v)z^{-1}} = \frac{0.100 z}{z - 0.900}$$

Its unique system pole lies at $z_p = 1 - \alpha_v = 0.900$ strictly inside the unit circle ($\left|z_p\right| < 1$), ensuring unconditional bounded-input bounded-output (BIBO) stability with unity DC gain ($H_v(1) = 1.0$) and zero overshoot.

#### Equivalent Continuous Time Constant & Cutoff Frequency
Mapping the discrete exponential pole via forward-Euler approximation $z_p = \frac{\tau_v}{\tau_v + \Delta t} \implies \alpha_v = \frac{\Delta t}{\tau_v + \Delta t}$ yields the exact continuous-time equivalent first-order plant $H_v(s) = \frac{1}{\tau_v s + 1}$ with time constant:

$$\tau_v = \Delta t \left(\frac{1 - \alpha_v}{\alpha_v}\right) = 0.020 \left(\frac{0.900}{0.100}\right) = 0.180\text{ s}$$

Its $-3\text{ dB}$ low-pass corner frequency is:

$$f_{-3\text{dB}, v} = \frac{1}{2\pi \tau_v} = \frac{1}{2\pi (0.180)} = 0.884\text{ Hz}$$

and the $95\%$ step settling time ($1 - e^{-3} \approx 0.9502$) equals:

$$t_{95\%} = 3 \tau_v = 3(0.180\text{ s}) = 0.540\text{ s} \quad (27\text{ control ticks})$$

This $0.540\text{ s}$ inertial ramp aligns directly with the physical mechanical latency of loaded femur drives and mirrors the velocity time constant integrated downstream in inertial-kinematic odometry estimation.

### B. Secondary Joint-Space Micro-Jerk Damper & Workspace Clamping

Following differential IK resolution, computed joint angles $\mathbf{q}_{cmd}[k]$ traverse a fast secondary first-order micro-jerk damper ($\alpha_q = 0.500$, $z_p = 0.500$, $\tau_q = 0.020\text{ s}$, $f_{-3\text{dB}, q} = 7.958\text{ Hz}$) smoothing high-frequency discretization noise during stance-to-swing phase transitions without introducing discernible phase lag across the $1.25\text{ Hz}$ gait cycle ($T = 0.80\text{ s}$).

Finally, hard collision boundary clamps safeguard the physical brackets immediately prior to topic publication. Tables II and III summarize complete kinematic scaling bounds and discrete filter dynamic properties across the integrated gait engine.

**TABLE II: WORKSPACE CONFIGURATION, STRIDE PARAMETERS, AND KINEMATIC CLAMPS**

| Kinematic / Gait Parameter | Symbol | Calibrated Value | Physical Constraint &amp; Engineering Role |
| :--- | :--- | :--- | :--- |
| **Segment Lengths (Coxa, Femur, Tibia)** | $l_1, l_2, l_3$ | 0.054, 0.066, 0.120 m | 240.0 mm max radial reach; $L_{in} \le 0.185\text{ m}$ singularity guard |
| **Confirmed Stance Equilibrium** | $\mathbf{q}_{confirmed}$ | $\left[0.0, +0.8, -0.8\right]^T\text{ rad}$ | Belly clearance ($+45.84^\circ$ femur lift, $-45.84^\circ$ tibia drop) |
| **Omnidirectional Stride Envelope** | $s_x, s_y, s_t, h_{sw}$ | 0.050, 0.020, 0.040, 0.040 m | Bounded stride preventing workspace corner clipping |
| **Stance Turn Relief Amplitude** | $\delta_{turn}$ | 0.015 m (15.0 mm) | Phase-gated foot unloading under high yaw commands |
| **Engine Joint Clamps (Coxa / Tibia)** | $\theta_1$ / $\theta_3$ | [-0.8, +0.8] / [-1.5, +0.3] rad | Symmetric coxa sweep limit &amp; tibia inversion guard |
| **Femur Rear vs. Front/Mid Clamps** | $\theta_2$ (LR,RR / Other) | [-0.3, +1.2] / [-0.3, +1.5] rad | Bracket collision clearance for rear appendages |

**TABLE III: CASCADED DISCRETE-TIME FILTER DYNAMIC PROPERTIES ($f_s = 50\text{ Hz}$, $\Delta t = 0.020\text{ s}$)**

| Conditioning Filter Stage | Gain $\alpha$ | Discrete Pole $z_p$ | Time Constant $\tau$ | Corner $f_{-3\text{dB}}$ | Settling Time $t_{95\%}$ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Stage 1: Twist Velocity Filter** | 0.100 | 0.900 (BIBO Stable) | 0.180 s | 0.884 Hz | **0.540 s (27 ticks)** |
| **Stage 2: Joint Micro-Jerk Filter** | 0.500 | 0.500 (BIBO Stable) | 0.020 s | 7.958 Hz | **0.060 s (3 ticks)** |

---

## VI. SYSTEM VERIFICATION & DYNAMIC BEHAVIOR ANALYSIS

Integrating the dual-IK delta architecture, smoothstep FSM, and cascaded exponential conditioners inside the unified $50\text{ Hz}$ ROS gait engine eliminated startup current brownouts and structural ringing during physical deployment carrying the $1.20\text{ kg}$ dorsal LiDAR turret:

- *Zero Stationary Drift:* During idle commands ($\left|v_x\right|, \left|v_y\right|, \left|v_t\right| \le 0.01$), phase timer progression freezes ($\Delta t_{phase} = 0$) and $\Delta\mathbf{q} \equiv \mathbf{0}$, keeping all 18 appendages locked identically onto $\left[0.000, +0.800, -0.800\right]^T\text{ rad}$ without cyclic wobble.
- *Impact-Free Initialization &amp; Shutdown:* Over the $2.0\text{ s}$ smoothstep lift, actuator demands rise smoothly from zero velocity rather than stepping instantaneously across $0.80\text{ rad}$, eliminating upward hop impulses. Controlled SIGINT teardown returns all servos monotonically to ground rest before port closure.
- *High-Frequency Attenuation:* At harmonic excitation frequencies near structural brace resonance ($f \approx 10\text{ Hz}$), the cascaded velocity filter suppresses input command steps by &gt; 21 dB ($\left|H_v\right| = 0.088$ at $10\text{ Hz}$), preserving clean horizontal LiDAR frame scan alignment.

---

## VII. CONCLUSION

This paper formulated and verified a complete real-time motion-conditioning framework tailored to heavy-payload articulated hexapods. Through Differential Kinematic Posture Preservation, elevated resting equilibrium poses co-exist seamlessly with exact local manipulator Jacobian tracking. Pairing Hermite boundary-value deployment/landing profiles ($s_3, s_5$) with a cascaded $50\text{ Hz}$ discrete exponential filter ($\tau_v = 0.180\text{ s}$) and phase-aware yaw turn relief suppresses impulsive mechanical shocks, protects compact gear trains, and stabilizes optical perception payloads.

---

## REFERENCES

[1] T. Miki et al., "Learning robust perceptive locomotion for quadrupedal robots in the wild," *Science Robotics*, vol. 7, no. 62, p. eabk2822, Jan. 2022.

[2] M. Camurri et al., "Pronto: A multi-sensor state estimator for legged robots in real-world scenarios," *Frontiers in Robotics and AI*, vol. 7, p. 68, May 2020.

[3] M. Hutter et al., "ANYmal—A highly mobile and dynamic quadrupedal robot," *IEEE Robotics & Automation Magazine*, vol. 23, no. 4, pp. 38–49, Dec. 2016.

[4] S. Seok et al., "Design principles for energy-efficient legged locomotion and implementation on the MIT Cheetah robot," *IEEE/ASME Transactions on Mechatronics*, vol. 20, no. 3, pp. 1117–1129, Jun. 2015.

[5] P. Gonzalez de Santos, E. Garcia, and J. Estremera, *Quadrupedal Locomotion: An Introduction to the Walking Robot Modern Science and Technology*. London, U.K.: Springer-Verlag, 2006.

[6] L. Biagiotti and C. Melchiorri, *Trajectory Planning for Automatic Machines and Robots*. Berlin, Germany: Springer, 2008.

[7] D. Belter and P. Skrzypczyński, "Rough terrain locomotion using an adaptive foot placement strategy for a multi-legged robot," *Journal of Field Robotics*, vol. 28, no. 5, pp. 767–785, Sep. 2011.

[8] J. J. Craig, *Introduction to Robotics: Mechanics and Control*, 3rd ed. Upper Saddle River, NJ, USA: Pearson Prentice Hall, 2005.

[9] B. Siciliano, L. Sciavicco, L. Villani, and G. Oriolo, *Robotics: Modelling, Planning and Control*. London, U.K.: Springer, 2009.

[10] C. D. Bellicoso et al., "Dynamic locomotion and whole-body control for quadrupedal robots," *IEEE Robotics and Automation Letters*, vol. 3, no. 4, pp. 4389–4396, Oct. 2018.

[11] T. Flash and N. Hogan, "The coordination of arm movements: An experimentally confirmed mathematical model," *Journal of Neuroscience*, vol. 5, no. 7, pp. 1688–1703, Jul. 1985.

[12] N. C. Singer and W. P. Seering, "Preshaping command inputs to reduce system vibration," *ASME Journal of Dynamic Systems, Measurement, and Control*, vol. 112, no. 1, pp. 76–82, Mar. 1990.

[13] A. V. Oppenheim and R. W. Schafer, *Discrete-Time Signal Processing*, 3rd ed. Upper Saddle River, NJ, USA: Prentice Hall, 2009.

[14] K. Lynch and F. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge University Press, 2017.

[15] S. Song and K. J. Waldron, *Machines That Walk: The Adaptive Suspension Vehicle*. Cambridge, MA, USA: MIT Press, 1989.

[16] F. Tedeschi and G. Carbone, "Design issues for hexapod walking robots," *Robotics*, vol. 3, no. 2, pp. 181–206, Jun. 2014.

[17] G. Bledt et al., "MIT Cheetah 3: Design and control of a robust, dynamic quadruped robot," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2018, pp. 2245–2252.

[18] A. MacFarlane and E. Croft, "Jerk-bounded manipulator trajectory planning: Design for real-time applications," *IEEE Transactions on Robotics and Automation*, vol. 19, no. 1, pp. 42–52, Feb. 2003.
