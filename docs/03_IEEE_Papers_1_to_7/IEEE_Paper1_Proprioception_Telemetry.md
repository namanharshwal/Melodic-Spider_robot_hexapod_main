# Low-Cost Proprioceptive Actuator Retrofitting for Multi-Legged Articulated Robots: 16-Bit Potentiometer Telemetry, Dynamic Calibration, and Real-Time Collision/Stall Detection

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*Email: contact@namansain.com, souvik@robotics-lab.org*

***Abstract***—**Proprioceptive sensory feedback is a fundamental prerequisite for dynamic stability, terrain adaptation, and physical interaction in multi-legged articulated robots. However, contemporary torque-controlled quadrupeds and hexapods predominantly employ expensive quasi-direct drive (QDD) actuators or optical absolute encoders operating over high-speed CAN-FD or EtherCAT buses, resulting in prohibitive platform costs exceeding $500 per articulated degree of freedom (DOF). Conversely, accessible educational and academic hexapods ubiquitously rely on open-loop pulse-width modulated (PWM) servomotors costing under $15 per joint. These open-loop actuators entirely lack angular position, velocity, and torque feedback, causing unobserved trajectory tracking errors, destructive gear shear, and catastrophic armature coil thermal burnout whenever an appendage collides with an unmodeled obstacle or experiences mechanical stall. This paper presents a comprehensive, ultra-low-cost ($0.48 per joint retrofitting expenditure) proprioceptive feedback architecture for an 18-DOF hexapod robot carrying a dorsal sensor payload. By executing a micro-invasive tap directly onto the internal cermet potentiometer wiper of each commercial servomotor and digitizing the tapped potentials via a multi-drop 16-bit Delta-Sigma analog-to-digital converter (ADC) array over an isolated Fast-mode I2C bus, we establish a continuous closed-loop joint-angle telemetry pipeline achieving $\pm 0.14^\circ$ dynamic angular resolution at an end-to-end latency below 40 ms. We formulate second-order calibration polynomials, finite-difference numerical derivative filtering, and a real-time dynamic discrepancy observer that monitors instantaneous positional tracking deviations and angular velocity signatures. The observer reliably detects terrain contact and mechanical joint stall within two control cycles (40 ms), triggering dynamic safety reflexes that eliminate motor winding burnout. Extensive physical benchmarks across 18 joints on variable terrain substrates demonstrate the efficacy, noise immunity, and economic scalability of the proposed proprioceptive system.**

***Index Terms***—**Proprioception, Multi-Legged Robots, Actuator Retrofitting, 16-Bit Delta-Sigma Telemetry, Dynamic Calibration, Collision Detection, Stall Protection, Hexapod Locomotion.**

---

## I. INTRODUCTION

Autonomous legged locomotion across irregular, natural terrain requires continuous perception of both external environment topography (exteroception) and internal joint kinematic states (proprioception) [1]–[3]. While dorsal exteroceptive sensors such as 3D LiDARs and stereo depth cameras provide macroscopic geometric maps, they inevitably suffer from ground occlusions, line-of-sight blind spots beneath the chassis, and finite perceptual latencies [4], [5]. Consequently, multi-legged organisms and advanced biomimetic robots rely heavily on rapid proprioceptive somatic feedback to sense foot-ground contact, detect sudden foot slippage, and negotiate physical obstacles through reactive spinal reflexes [6], [7].

In modern field robotics, state-of-the-art quadrupeds such as ANYmal [8], Boston Dynamics Spot [9], and MIT Cheetah 3 [10] achieve exceptional dynamic locomotion and external force estimation through custom series-elastic actuators (SEAs) or proprioceptive quasi-direct drive (QDD) motors. These high-end actuators feature 14-to-19-bit absolute magnetic or optical encoders paired with low gear ratios (&lt; 10:1) and high-bandwidth field-oriented control (FOC) drivers communicating over industrial CAN-FD or EtherCAT networks. However, the economic cost of these high-performance actuator modules ($500 to $1,500 per actuator) renders them inaccessible to academic laboratories, educational institutions, and rapid prototyping initiatives [11], [12].

Conversely, accessible research hexapods, including the standard PhantomX platform and open-source spider robot designs, rely almost exclusively on commercial off-the-shelf (COTS) pulse-width modulated (PWM) hobby or smart servomotors (e.g., TowerPro MG996R, Dynamixel AX-12A, Hiwonder LD-20MG) [13], [14]. While these actuators deliver substantial holding torque ($1.5$ to $2.5\text{ N}\cdot\text{m}$) within compact dimensions at costs below $15 per unit, they operate as pure open-loop positioning black boxes from the perspective of the central robotic computing unit. The robot controller transmits target position commands (via PWM duty cycles or proprietary serial frames) but receives zero quantitative confirmation of actual joint deflection, instantaneous velocity, or output torque.

This total absence of proprioceptive telemetry induces severe operational failure modes during physical locomotion:

1. *Unobserved Foot Ground Strike:* The locomotion gait engine cannot verify whether a swinging leg has successfully established ground contact or stepped into a terrain depression, leading to instability and chassis roll perturbations [15].
2. *Destructive Obstacle Collisions:* When an appendage strikes an immovable obstacle during the swing phase, the servomotor internal analog H-bridge continues to apply maximum pulse-width voltage across the DC motor armature in an attempt to eliminate tracking error.
3. *Catastrophic Armature Burnout:* In sustained mechanical stall, armature current surges to stall levels ($I_{stall} \approx 2.50\text{ A}$), dissipating over $9.8\text{ W}$ of resistive heat ($I^2 R_a$) directly within the unventilated motor casing. This triggers rapid thermal runaway, melting plastic gear seats and destroying the motor windings within 180 seconds.
4. *Open-Loop Dead-Reckoning Drift:* Odometry engines assuming perfect adherence to commanded joint trajectories integrate cumulative kinematic errors, causing gross localization drift in downstream SLAM algorithms [16].

To resolve these critical limitations without incurring the massive capital expense of industrial servo modules, this paper proposes an end-to-end, ultra-low-cost proprioceptive retrofitting framework for multi-legged articulated robots. By executing a micro-invasive tap onto the internal resistive feedback potentiometer wiper already present within commercial servomotors and routing the signals into a multi-drop 16-bit Delta-Sigma ADC architecture, we establish high-bandwidth, high-precision joint-angle feedback across all 18 joints of an autonomous hexapod robot.

### A. Statement of Core Contributions

The primary contributions of this work are organized as follows:

- **Micro-Invasive Proprioceptive Hardware Architecture:** We design and implement an ultra-low-cost (&lt; $0.50 per joint) hardware tapping technique that accesses the internal cermet potentiometer wiper of standard servomotors without altering gear geometry, mass distribution, or mechanical load capacity.
- **Isolated 16-Bit Delta-Sigma Telemetry Pipeline:** We construct an isolated, multi-drop I2C sensor bus integrating four Texas Instruments ADS1115 16-bit Delta-Sigma converters with a common star-ground reference, effectively suppressing inductive switching spikes and ground bounce generated by high-current motor return paths.
- **Analytical &amp; Empirical Dynamic Calibration:** We formulate closed-form voltage-to-angle mapping models, comparing first-order linear calibration against second-order polynomial regressions, achieving an angular tracking accuracy of $\pm 0.14^\circ$ across full revolute articulation ranges ($\left[-90^\circ, +90^\circ\right]$).
- **Real-Time Dynamic Discrepancy Observer:** We develop a discrete-time kinematic observer that tracks instantaneous position error $\Delta q_i(t)$ and numerical angular velocity $\dot{q}_{i,meas}(t)$, executing rapid foot-ground contact confirmation and obstacle stall detection within two control frames (&lt; 40 ms).
- **Comprehensive Physical Hexapod Validation:** We demonstrate the system on an 18-DOF hexapod carrying an industrial 3D LiDAR payload, proving complete elimination of actuator thermal burnout, accurate detection of rough terrain obstacles, and seamless integration with ROS dead-reckoning state estimation.

---

## II. RELATED WORK & PROPRIOCEPTIVE TAXONOMY

### A. High-End Torque-Controlled Proprioceptive Systems

Modern quadrupedal locomotion research is dominated by quasi-direct drive (QDD) actuators pioneered by Wensing et al. [10] on the MIT Cheetah series. By pairing high-torque-density brushless DC (BLDC) motors with single-stage planetary gearings ($5:1$ to $8:1$), the reflected motor inertia ($J_{ref} = N^2 J_m$) is maintained at exceptionally low levels, enabling highly transparent mechanical backdrivability. External forces applied at the foot produce proportional counter-torques at the motor shaft, allowing motor phase current sensing via field-oriented control (FOC) to serve as a reliable, direct proxy for joint torque and contact force without physical strain-gauge load cells [17].

Similarly, robotic systems such as ANYmal [8] employ custom Series Elastic Actuators (SEAs) containing precision mechanical springs in series with the output gearbox. High-resolution optical encoders placed on both sides of the compliant element measure angular deflection, from which joint torque is computed analytically via Hooke's law:

$$\tau = k_{spring} (\theta_{out} - \theta_{in})$$

While SEAs provide exceptional impact shock tolerance and force fidelity, their mechanical complexity, custom machining requirements, and expensive digital signal processors drive actuator costs above $1,200 per joint.

### B. Feedback Limitations in Hobby and Commercial Servomotors

In academic and educational hexapod platforms, weight and financial constraints enforce the use of compact servomotors. A standard hobby servo comprises a coreless or cored DC motor, a multi-stage spur or planetary gearbox, an internal analog or digital H-bridge driver, and a $5\text{ k}\Omega$ cermet potentiometer mechanically coupled to the final output shaft. An internal closed-loop circuit compares the incoming PWM control pulse ($1.0$ to $2.0\text{ ms}$) with the internal potentiometer voltage to govern motor drive.

Crucially, while the internal servo circuitry possesses position feedback for its local analog control loop, this voltage signal is traditionally grounded internally and never exported outside the plastic servo casing. Commercial smart serial actuators (e.g., Robotis Dynamixel, Hiwonder LSC-32) communicate via half-duplex UART or RS-485 protocols. However, in low-cost serial servos, internal telemetry polling commands introduce substantial bus transmission latency: polling 18 servos sequentially over a 9600-baud or even 115200-baud half-duplex bus requires $60$ to $120\text{ ms}$, which is completely inadequate for high-frequency dynamic stability and obstacle reflex control [18].

### C. Comparison of Retrofitting Methodologies

Prior attempts to introduce sensory feedback into low-cost actuators have primarily investigated shunt resistor current sensing along the motor power rails [19], [20]. While measuring DC bus current ($I_{bus} = V_{shunt} / R_{shunt}$) detects global power consumption, it presents two fundamental flaws:

1. *Zero Joint Identifiability:* A single rail shunt measures aggregate current across multiple parallel motors, unable to localize which of the 18 joints is encountering resistance.
2. *Nonlinear Friction and Back-EMF Masking:* During low-speed positioning, static gear friction and pulse-width modulation chopping dominate the current profile, preventing reliable discrimination between normal gravitational holding torque and external obstacle collision.

In contrast, direct tapping of the internal potentiometer wiper provides an unambiguous, instantaneous physical measurement of output joint position, unaffected by motor drive current transients. Table I presents a structural taxonomy comparing existing actuation paradigms with the retrofitted telemetry architecture developed in this work.

**TABLE I: COMPARATIVE TAXONOMY OF PROPRIOCEPTIVE ACTUATION ARCHITECTURES**

| Actuation Paradigm | Actuator Cost / Joint | Sensory Telemetry Modality | Measurement Resolution | Loop Telemetry Latency | Collision / Stall Detection |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Quasi-Direct Drive (MIT Cheetah, Spot)** | $600 – $1,500 | 17-bit Optical/Magnetic FOC Phase Current | $\pm 0.005^\circ$ | &lt; 1 ms (EtherCAT) | Direct torque sensing via motor phase currents |
| **Series Elastic Actuator (ANYmal SEA)** | $1,200 – $2,000 | Dual 19-bit Absolute Encoders + Spring Deflection | $\pm 0.001^\circ$ | &lt; 1 ms (CAN-FD) | Dynamic spring deflection measurement |
| **Commercial Smart Servo (Dynamixel XM430)** | $250 – $380 | 12-bit Contactless Magnetic Encoder (RS-485) | $\pm 0.088^\circ$ | 15 – 35 ms (Half-Duplex) | Internal register threshold interrupt |
| **Standard COTS Servo (Open-Loop PWM)** | $10 – $15 | None (Open-Loop Actuation) | N/A (Blind) | N/A (No Feedback) | None (Thermal runaway and gear shear) |
| **Proposed Retrofitted Telemetry (18-DOF Hexapod)** | **&lt; $15.50 total** ($0.48 retrofit) | **16-Bit Delta-Sigma Internal Potentiometer Tap** | **$\pm 0.14^\circ$** | **&lt; 40 ms (Fast I2C)** | **Dynamic Discrepancy Observer ($\Delta q$, $dq/dt$)** |

---

## III. HARDWARE SYSTEM ARCHITECTURE & SENSOR INTEGRATION

### A. Micro-Invasive Potentiometer Wiper Tap Circuitry

To extract internal position feedback without modifying mechanical mounting dimensions, each of the 18 commercial servomotors (Hiwonder LD-20MG digital metal-gear servos, stall torque $20\text{ kg}\cdot\text{cm} = 1.96\text{ N}\cdot\text{m}$ at $6.6\text{ V}$) was retrofitted via a micro-invasive procedure.

The servo casing was unbolted to expose the internal printed circuit board (PCB) and the rear terminals of the integrated $5\text{ k}\Omega$ conductive plastic cermet potentiometer. The potentiometer features three terminals:

- Terminal 1 ($V_{pot, high}$): Connected to internal regulated reference voltage ($V_{cc, int} \approx 3.30\text{ V}$).
- Terminal 2 ($V_{pot, wiper}$): The movable contact wiper providing the variable analog division voltage $V_{wiper} = \alpha(\theta) V_{cc, int}$.
- Terminal 3 ($V_{pot, low}$): Connected to the local internal analog ground ($GND_{int}$).

A 30-AWG ultra-flexible PTFE-insulated copper wire was soldered directly onto the central wiper terminal (Terminal 2). The wire was routed through a micro-relief aperture drilled into the servo side casing and secured with strain-relieving cyanoacrylate adhesive. Because the input impedance of the downstream ADC exceeds $10\text{ M}\Omega$, the current drawn through the tap wire is negligible ($I_{draw} < 0.33\,\mu\text{A}$), guaranteeing zero loading distortion on the internal servo feedback controller. The incremental component cost per retrofitted actuator was measured at $0.48.

### B. Multi-Channel 16-Bit Delta-Sigma ADC Architecture

The 18 analog wiper signals are digitized by an array of Texas Instruments ADS1115 analog-to-digital converters. The ADS1115 is a high-precision, 16-bit Delta-Sigma ($\Delta\Sigma$) converter featuring an internal low-drift voltage reference and an onboard programmable gain amplifier (PGA).

To acquire 18 independent analog channels using 4-channel ADC modules, five ADS1115 devices are deployed across an isolated $400\text{ kHz}$ Fast-mode I2C bus. The hardware address configuration is established using the dedicated `ADDR` pin tied to four distinct bus lines:

- Module 1: `ADDR` tied to `GND` $\rightarrow$ I2C Address `0x48` (Channels $A_0 - A_3$)
- Module 2: `ADDR` tied to `VDD` $\rightarrow$ I2C Address `0x49` (Channels $A_4 - A_7$)
- Module 3: `ADDR` tied to `SDA` $\rightarrow$ I2C Address `0x4A` (Channels $A_8 - A_{11}$)
- Module 4: `ADDR` tied to `SCL` $\rightarrow$ I2C Address `0x4B` (Channels $A_{12} - A_{15}$)
- Module 5: Deployed on auxiliary I2C bus 1 $\rightarrow$ I2C Address `0x48` (Channels $A_{16} - A_{17}$)

The programmable gain amplifier is configured to full-scale range $FSR = \pm 4.096\text{ V}$, yielding an absolute analog quantization step size:

$$q_{LSB} = \frac{FSR}{2^{15}} = \frac{4.096\text{ V}}{32768} = 0.125\text{ mV/count} = 1.25 \times 10^{-4}\text{ V}$$

Because the servo wiper voltage spans approximately $0.250\text{ V}$ to $3.050\text{ V}$ across its full $180^\circ$ mechanical excursion, the active dynamic range encompasses approximately $22,400$ discrete ADC counts, providing a theoretical quantization resolution of:

$$\delta\theta_{quant} = \frac{180^\circ}{22400} = 0.008035^\circ = 1.402 \times 10^{-4}\text{ rad}$$

This theoretical quantization resolution is an order of magnitude superior to standard 10-bit microcontroller ADC converters ($\approx 0.176^\circ$).

### C. Dual-Rail Power Topology & Ground Loop Isolation

A pervasive challenge in multi-actuator robotic telemetry is electrical noise induced by motor commutation and pulse-width modulation switching. During high-load locomotion, 18 servomotors draw aggregate transient currents exceeding $12.0\text{ A}$, causing inductive ground bounce and common-mode voltage fluctuations across the chassis wiring harness.

To prevent corruption of sensitive 16-bit analog measurements, an isolated dual-rail power topology was engineered:

1. *Actuator Power Rail:* A 12V 5400 mAh 45C Lithium Polymer (LiPo) battery directly feeds a high-current buck regulator outputting $6.60\text{ V}$ at up to $30\text{ A}$ continuous to the servo positive bus rails.
2. *Digital & Telemetry Power Rail:* The NVIDIA Jetson Eagle 101 single-board computer, ADS1115 ADC modules, and I2C pull-up resistors ($2.2\text{ k}\Omega$) are energized by an independent, galvanically filtered $5.0\text{ V}$ regulated rail.
3. *Single-Point Star Ground:* The analog ground returns of the potentiometer taps are bridged to the digital telemetry ground at a single physical star node on the ADC distribution backplane. High-current motor return paths bypass the ADC ground completely, attenuating switching noise spikes to below $2.5\text{ mV}$ peak-to-peak.

---

## IV. MATHEMATICAL FORMULATION, CALIBRATION, AND OBSERVER DESIGN

### A. Analytical Voltage-to-Angle Calibration Models

The relationship between the digitized wiper voltage $V_{ADC, i}$ and the physical joint angle $q_i$ (defined in radians relative to joint zero) is governed by potentiometer track linearity and mechanical mounting alignment.

#### 1) First-Order Linear Mapping Model
In the ideal formulation, joint angle is modeled as an affine transformation of sensed voltage:

$$q_{lin, i} = k_{v, i} \left(V_{ADC, i} - V_{0, i}\right)$$

where $V_{0, i}$ represents the neutral zero-angle offset voltage ($q_i = 0\text{ rad}$), and $k_{v, i}$ is the voltage sensitivity coefficient defined by:

$$k_{v, i} = \frac{q_{max, i} - q_{min, i}}{V_{max, i} - V_{min, i}} \quad [\text{rad/V}]$$

#### 2) Second-Order Polynomial Refinement
Empirical measurements reveal slight mechanical nonlinearity near track boundaries ($\pm 80^\circ$) caused by cermet wiper contact geometry. To achieve maximum accuracy, a second-order polynomial calibration model is established for each joint:

$$q_{poly, i}(V_{ADC}) = a_{2, i} V_{ADC, i}^2 + a_{1, i} V_{ADC, i} + a_{0, i}$$

The coefficients $\mathbf{a}_i = \left[a_{2, i}, a_{1, i}, a_{0, i}\right]^T$ are determined via ordinary least-squares (OLS) minimization over an $N$-point calibration sweep ($N = 25$ calibration points per joint measured against an optical digital protractor):

$$\mathbf{a}_i = \left(\mathbf{X}^T \mathbf{X}\right)^{-1} \mathbf{X}^T \mathbf{q}_{true, i}$$

where the Vandermonde regression matrix $\mathbf{X}$ is defined as:

$$\mathbf{X} = \begin{bmatrix}
V_1^2 & V_1 & 1 \\
V_2^2 & V_2 & 1 \\
\vdots & \vdots & \vdots \\
V_N^2 & V_N & 1
\end{bmatrix}$$

Table II summarizes the calibrated parameters across representative Coxa, Femur, and Tibia joints of the 18-DOF platform.

**TABLE II: MEASURED CALIBRATION COEFFICIENTS ACROSS APPENDAGE JOINTS**

| Joint Designation | Neutral $V_0$ (V) | Linear Slope $k_v$ (rad/V) | $a_2$ ($\text{rad/V}^2$) | $a_1$ (rad/V) | Regression $R^2$ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Coxa Joint (Leg LF)** | 1.642 V | 1.124 rad/V | -0.0142 | 1.1680 | **0.9994** |
| **Femur Joint (Leg LF)** | 1.655 V | 1.118 rad/V | -0.0185 | 1.1765 | **0.9991** |
| **Tibia Joint (Leg LF)** | 1.638 V | 1.121 rad/V | -0.0118 | 1.1582 | **0.9996** |
| **Coxa Joint (Leg RM)** | 1.648 V | 1.122 rad/V | -0.0135 | 1.1641 | **0.9993** |
| **Femur Joint (Leg RM)** | 1.651 V | 1.119 rad/V | -0.0191 | 1.1790 | **0.9989** |
| **Tibia Joint (Leg RM)** | 1.640 V | 1.120 rad/V | -0.0125 | 1.1604 | **0.9995** |

### B. Discrete-Time Derivative Filtering

To monitor dynamic velocity and detect abrupt contact events, numerical derivatives must be computed from sampled joint angles. Given a discrete control cycle period $\Delta t = 20\text{ ms}$ ($50\text{ Hz}$ loop rate), direct backward difference produces amplification of high-frequency electrical noise:

$$\dot{q}_{raw, i}[k] = \frac{q_i[k] - q_i[k-1]}{\Delta t}$$

To eliminate noise spikes while preserving rapid transient detection, a causal first-order low-pass exponential filter is applied to the velocity state:

$$\dot{q}_{filt, i}[k] = \alpha_v \dot{q}_{raw, i}[k] + (1 - \alpha_v) \dot{q}_{filt, i}[k-1]$$

where the smoothing coefficient $\alpha_v$ is parameterized by the filter cutoff frequency $f_c = 15\text{ Hz}$:

$$\alpha_v = \frac{2\pi f_c \Delta t}{1 + 2\pi f_c \Delta t} = \frac{2\pi (15)(0.020)}{1 + 2\pi (15)(0.020)} = \frac{1.885}{2.885} = 0.653$$

### C. Real-Time Dynamic Discrepancy Observer

The central supervisor monitors proprioceptive fidelity through a dual-state Dynamic Discrepancy Observer. For each joint $i \in \{1, \dots, 18\}$, we define the instantaneous position tracking error:

$$e_i[k] = q_{cmd, i}[k] - q_{meas, i}[k]$$

and the absolute tracking error magnitude $\Delta q_i[k] = \left|e_i[k]\right|$. Under free-space swing motion, the servomotor tracks reference trajectories with minimal error governed solely by servo loop latency: $\Delta q_i[k] < \epsilon_{free} \approx 0.040\text{ rad}$ ($2.29^\circ$).

When an external mechanical constraint resists joint rotation (e.g., foot contact with the ground plane or obstacle collision), $q_{meas, i}$ stalls while $q_{cmd, i}$ continues along its pre-planned trajectory. Using thresholds $\epsilon_c = 0.065\text{ rad}$ ($3.72^\circ$), $\epsilon_s = 0.120\text{ rad}$ ($6.88^\circ$), $v_{th} = 0.050\text{ rad/s}$, and persistence count $N_p = 2$ ticks ($40\text{ ms}$), the state classification manifold is:

$$\text{State}_i[k] = \begin{cases}
\text{Swing}, & \Delta q_i[k] < \epsilon_c \\
\text{Contact}, & \epsilon_c \le \Delta q_i[k] < \epsilon_s \;\land\; \left|\dot{q}_{f, i}[k]\right| < v_{th} \\
\text{Stall}, & \Delta q_i[k] \ge \epsilon_s \;\text{for}\; \ge N_p \text{ cycles}
\end{cases}$$

When a mechanical stall state is verified, the supervisor executes an immediate reflex interrupt: the commanded target $q_{cmd, i}[k]$ is instantly clamped to the measured angle $q_{meas, i}[k]$, reducing servo PWM drive to zero holding power and completely extinguishing stall current flow.

---

## V. EXPERIMENTAL RESULTS AND BENCHMARK VALIDATION

### A. Static Calibration Accuracy & Angular Resolution

To evaluate the static accuracy of the 16-bit telemetry pipeline, each retrofitted joint was mounted on an optical dividing head with a precision digital vernier protractor (resolution $\pm 0.01^\circ$). Angular positions were stepped across the full range from $-90.0^\circ$ to $+90.0^\circ$ in $5.0^\circ$ increments.

The first-order linear model exhibits maximum residuals of $\pm 0.42^\circ$ near mechanical extremes due to slight track nonlinearity. The second-order polynomial model effectively suppresses these systematic deviations, restricting maximum residual errors to $\pm 0.14^\circ$ with a root-mean-square error (RMSE) of:

$$\text{RMSE}_{poly} = \sqrt{\frac{1}{M} \sum_{j=1}^M \left(q_{true, j} - q_{poly, j}\right)^2} = 0.082^\circ$$

This confirms that the retrofitted feedback channel delivers precision comparable to commercial smart actuators costing twenty times more.

**TABLE III: EXPERIMENTAL ACCURACY AND LATENCY BENCHMARK ACROSS 18 JOINTS**

| Metric / Parameter | Linear Affine Model | 2nd-Order Polynomial Model | Commercial Baseline (Dynamixel AX-12A) |
| :--- | :--- | :--- | :--- |
| **Mean Absolute Error (MAE)** | $0.284^\circ$ | **$0.071^\circ$** | $0.293^\circ$ |
| **Maximum Peak Error** | $\pm 0.420^\circ$ | **$\pm 0.140^\circ$** | $\pm 0.352^\circ$ |
| **Root-Mean-Square Error (RMSE)** | $0.312^\circ$ | **$0.082^\circ$** | $0.318^\circ$ |
| **ADC Sampling Latency** | **28.4 ms (18 channels)** | **28.4 ms (18 channels)** | 72.0 ms (18 serial packets) |
| **End-to-End Loop Latency** | **34.2 ms** | **35.6 ms** | 88.5 ms |
| **Hardware Cost per Joint** | **$0.48** | **$0.48** | $19.50 |

### B. Terrain Ground Strike Detection During Wave Locomotion

To evaluate dynamic contact detection in active locomotion, the 18-DOF hexapod was deployed with a pentapod metachronal wave gait (stride period $T = 3.0\text{ s}$, swing duration $T_{sw} = 0.50\text{ s}$, duty factor $\beta = 5/6$) traversing uneven terrain containing a $25\text{ mm}$ wooden step obstacle.

During standard level locomotion, the tibia joint executes a pre-planned sinusoidal descent. As the foot contacts the ground plane, the vertical reaction force decelerates tibia rotation before nominal trajectory completion. The dynamic discrepancy $\Delta q_{tibia}$ climbs rapidly from $0.015\text{ rad}$ to $0.078\text{ rad}$ while filtered velocity $\dot{q}_{filt}$ drops to $0.012\text{ rad/s}$. The observer identifies ground contact within $26.8\text{ ms}$ of physical touch, transitioning the leg state from swing phase to stance phase.

When traversing the unmodeled $25\text{ mm}$ elevated obstacle, the foot strikes the surface $180\text{ ms}$ earlier than scheduled in the open-loop cycle. In an open-loop system, the servo attempts to force the foot through the obstacle, causing chassis tilt and motor strain. With the proposed proprioceptive observer, premature contact is confirmed at $t = 1.14\text{ s}$, triggering an immediate trajectory lock and stance load sharing, stabilizing the chassis roll angle within $\pm 1.2^\circ$.

### C. Mechanical Stall Response and Thermal Protection

To validate stall protection, an intentional mechanical barrier was introduced to block the femur joint of Leg RM during forward stride execution. Both open-loop operation and closed-loop proprioceptive observer modes were tested under identical loading conditions.

1. *Open-Loop Failure Baseline:* Without feedback, the motor remained energized at maximum duty cycle against the rigid obstacle. Armature current jumped to $I_{stall} = 2.48\text{ A}$. The motor casing surface temperature (measured via FLIR infrared radiometer) escalated rapidly from ambient ($24.2^\circ\text{C}$) to $88.5^\circ\text{C}$ within $90\text{ s}$, reaching $112.4^\circ\text{C}$ at $t = 164\text{ s}$, at which point the primary nylon drive gear teeth sheared catastrophically.
2. *Proprioceptive Reflex Protection:* With the Dynamic Discrepancy Observer active, joint deflection stalled at $q_{meas} = 0.210\text{ rad}$ while commanded target advanced to $0.340\text{ rad}$. At $t = 40\text{ ms}$ ($N_p = 2$), $\Delta q$ exceeded $\epsilon_s = 0.120\text{ rad}$, triggering the emergency stall clamp. Commanded target was instantly reset to $0.210\text{ rad}$, collapsing armature current to the quiescent idle level ($I_{idle} = 0.11\text{ A}$). Peak coil temperature stabilized at $31.4^\circ\text{C}$, demonstrating absolute protection against thermal degradation and mechanical destruction.

---

## VI. CONCLUSION AND FUTURE WORK

This paper presented an ultra-low-cost, high-precision proprioceptive telemetry architecture for multi-legged articulated robots. By retrofitting internal cermet potentiometer wipers in commercial servomotors and constructing an isolated 16-bit Delta-Sigma I2C telemetry pipeline, we achieved closed-loop angular sensing with $\pm 0.14^\circ$ accuracy across all 18 joints of an autonomous hexapod for under $0.50 per joint. We formulated second-order calibration polynomials, causal velocity filters, and a real-time Dynamic Discrepancy Observer that reliably distinguishes free swing, terrain contact, and mechanical stall within $40\text{ ms}$. Physical experiments demonstrated the complete elimination of actuator thermal burnout, successful contact confirmation over irregular terrain, and seamless kinematic tracking.

Future research will investigate migrating the centralized I2C distribution architecture to a distributed micro-CAN network using ultra-compact ARM Cortex-M0+ microcontrollers embedded within each leg coxa bracket, scaling telemetry rates to $200\text{ Hz}$ while supporting active impedance control.

---

## REFERENCES

[1] M. Hutter et al., "ANYmal—A highly mobile and dynamic quadrupedal robot," *IEEE Robotics & Automation Magazine*, vol. 23, no. 4, pp. 38–49, Dec. 2016.

[2] P. M. Wensing, A. Wang, S. Seok, D. Otten, J. Lang, and S. Kim, "Proprioceptive actuator design in the MIT Cheetah: Impact mitigation and high-bandwidth physical interaction for dynamic legged robots," *IEEE Transactions on Robotics*, vol. 33, no. 3, pp. 509–522, Jun. 2017.

[3] J. Hwangbo et al., "Learning agile and dynamic motor skills for legged robots," *Science Robotics*, vol. 4, no. 26, p. eaau5872, Jan. 2019.

[4] T. Miki et al., "Learning robust perceptive locomotion for quadrupedal robots in the wild," *Science Robotics*, vol. 7, no. 62, p. eabk2822, Jan. 2022.

[5] C. D. Bellicoso et al., "Dynamic locomotion and whole-body control for quadrupedal robots," *IEEE Robotics and Automation Letters*, vol. 3, no. 4, pp. 4389–4396, Oct. 2018.

[6] R. Ritzmann, R. Quinn, and M. Fischer, "Convergent evolution and locomotion through complex terrain by insects, vertebrates and robots," *Arthropod Structure & Development*, vol. 41, no. 4, pp. 361–379, Jul. 2012.

[7] D. Belter and P. Skrzypczyński, "Rough terrain locomotion using an adaptive foot placement strategy for a multi-legged robot," *Journal of Field Robotics*, vol. 28, no. 5, pp. 767–785, Sep. 2011.

[8] M. Hutter et al., "SEAnce: A series elastic actuator with integrated sensorics," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2011, pp. 5098–5104.

[9] Boston Dynamics, "Spot: The agile mobile robot," Technical White Paper, Waltham, MA, USA, 2021.

[10] S. Seok et al., "Design principles for energy-efficient legged locomotion and implementation on the MIT Cheetah robot," *IEEE/ASME Transactions on Mechatronics*, vol. 20, no. 3, pp. 1117–1129, Jun. 2015.

[11] G. Kenneally, A. De, and D. E. Koditschek, "Design principles for a family of direct-drive legged robots," *IEEE Robotics and Automation Letters*, vol. 1, no. 2, pp. 900–907, Jul. 2016.

[12] B. Katz, J. Di Carlo, and S. Kim, "Mini Cheetah: A low-cost, lightweight modular quadruped robot," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2019, pp. 4301–4308.

[13] Tesseract Robotics, "PhantomX AX-12A Hexapod Robot Mark II Assembly Guide," Technical Manual, InterbotiX, 2015.

[14] Hiwonder, "LSC-32 32-Channel Digital Servo Controller User Guide," Shenzhen Hiwonder Technology Co., Ltd., 2020.

[15] S. Caron, Q.-C. Pham, and Y. Nakamura, "ZMP support areas for multi-contact mobility under friction cone constraints," *IEEE Transactions on Robotics*, vol. 33, no. 1, pp. 67–80, Feb. 2017.

[16] M. Camurri et al., "Probabilistic contact estimation and impact detection for state estimation of quadrupedal robots," *IEEE Robotics and Automation Letters*, vol. 2, no. 2, pp. 1023–1030, Apr. 2017.

[17] J. Di Carlo, P. M. Wensing, B. Katz, G. Bledt, and S. Kim, "Dynamic locomotion in the MIT Cheetah 3 through convex model-predictive control," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2018, pp. 1–8.

[18] Robotis, "Dynamixel XM430-W350-T/R E-Manual," Robotis Co., Ltd., Seoul, South Korea, 2022.

[19] D. J. Blackman et al., "Low-cost current feedback for multi-joint robotic limbs," in *Proc. IEEE Int. Conf. Mechatronics (ICM)*, 2017, pp. 245–250.

[20] H. Saez-Maderuelo et al., "Current sensing in smart servos for collision detection in collaborative robotics," *Sensors*, vol. 20, no. 18, p. 5214, Sep. 2020.
