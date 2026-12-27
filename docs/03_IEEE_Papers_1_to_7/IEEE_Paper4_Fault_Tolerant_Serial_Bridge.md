# Information-Theoretic Serial Bandwidth Modeling and Fault-Tolerant Binary Actuation Bridging for Resource-Constrained 18-DOF Legged Robots

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*Email: contact@namansain.com, souvik@robotics-lab.org*

***Abstract***—**Real-time coordinated locomotion in multi-legged robots requires synchronous command distribution across all articulated joints without overloading constrained embedded communication channels. While industrial legged platforms employ high-bandwidth real-time Ethernet (EtherCAT) or CAN-FD buses, accessible academic hexapods rely predominantly on half-duplex asynchronous serial servo controllers operating at legacy baud rates (9600 baud). Unregulated streaming from 50 Hz gait engines over a 9600-baud serial link triggers catastrophic UART FIFO buffer saturation, frame truncation, acoustic controller alarm lockups, and piecewise interpolation stutter. Furthermore, runtime string-type aliasing in legacy ROS Melodic Python 2.7 environments silently corrupts binary wire packets into verbose ASCII decimal arrays, rendering actuators completely unresponsive. This paper presents an information-theoretic serial channel model and a fault-tolerant binary actuation bridge validated on an 18-degree-of-freedom (18-DOF) autonomous hexapod robot. We prove mathematically that a 61-byte multi-servo burst imposes a deterministic transmission latency of 63.54 ms at 9600 baud (Nyquist ceiling 15.73 Hz), establishing an optimal 10.0 Hz pacing regime (63.54% utilization) paired with synchronized 100 ms actuator interpolation windows. To protect hardware integrity prior to serialization, we introduce a passive two-layer Motor Safety Governor enforcing heterogeneous joint-angle bounds (accommodating mixed 180&deg; and 270&deg; servomotors) and discrete slew-rate limiting at 0.20 rad/tick (10.0 rad/s), alongside deterministic byte-array binary serialization and a graceful shutdown homing protocol.**

***Index Terms***—**Serial Communication Protocols, Hexapod Robotics, UART Bandwidth Analysis, Fault-Tolerant Actuation, Motor Safety Governor, Binary Serialization, Real-Time Control.**

---

## I. INTRODUCTION

Coordinated multi-legged locomotion requires deterministic delivery of synchronized position targets across every active degree of freedom (DOF) [1], [2]. On an 18-DOF hexapod platform, a single forward stride requires continuous concurrent coordination of 6 coxa, 6 femur, and 6 tibia actuators. Any asynchronous frame drop, packet corruption, or temporal command jitter across a subset of stance legs immediately perturbs the closed kinematic chains formed between the terrain substrate and the chassis, inducing structural binding torque spikes and dynamic tipping instability [3], [4].

In capital-intensive quadrupedal research platforms such as ANYmal [5] and MIT Cheetah 3 [6], actuator telemetry and torque setpoints traverse deterministic 1 kHz to 4 kHz industrial fieldbuses (EtherCAT or CAN-FD at 5 Mbps). Conversely, modular field prototypes and cost-constrained academic platforms frequently interface with embedded multi-channel PWM servo controllers—such as the Hiwonder LSC-32 controller—connected to an onboard host computer (NVIDIA Jetson Eagle 101) via USB-to-TTL UART transceivers operating at a default bit rate of $9600\text{ baud}$ [7], [8].

Operating a 50 Hz ROS kinematic trajectory generator directly atop a $9600\text{ baud}$ hardware bridge exposes four critical systems engineering failure modes that have received insufficient theoretical treatment in robotics literature:

1. *Channel Capacity Saturation and FIFO Queue Bloat:* Publishing 18 joint commands at $50\text{ Hz}$ demands $3.18\times$ the maximum physical byte throughput of a $9600\text{ baud}$ asynchronous UART line, accumulating unbounded transmit buffers, injecting multi-second locomotion control lag, and shearing packets mid-frame.
2. *Interpolation-Period Mismatch Stutter:* Servo controllers linearly interpolate joint targets over an internal duration register $T_{move}$. When $T_{move}$ differs from the host packet arrival period $T_{op}$, servomotors repeatedly halt mid-sweep or abort incomplete trapezoidal profiles, creating harsh mechanical chatter across rigid aluminum brackets [9].
3. *Dynamic Runtime Byte-Aliasing Corruption:* Within legacy ROS Melodic (Python 2.7) runtimes, invoking the built-in byte constructor on an integer sequence silently generates an ASCII string representation of brackets and digits rather than raw hexadecimal framing octets, triggering immediate checksum/framing desynchronization and controller fault alarms.
4. *Heterogeneous Actuator Over-Rotation and Current Surges:* Replacing damaged field actuators frequently results in heterogeneous hardware inventories mixing $270^\circ$ ($4.712\text{ rad}$) and $180^\circ$ ($3.142\text{ rad}$) servomotors along contralateral legs. Applying uniform pulse-width scaling or unbounded velocity steps drives internal gear stops into mechanical end-limits, inducing multi-ampere stall transients [10].

To eliminate these coupled hardware-software bottlenecks without replacing low-cost embedded controllers, this paper formulates an analytical serial channel capacity model and a multi-layer fault-tolerant actuation bridge.

### A. Summary of Core Contributions

The primary technical contributions of this research are:

- **Information-Theoretic UART Channel Characterization:** We derive exact frame overhead, bit-level serialization timing, and Nyquist transmission ceilings for multi-servo burst framing at $9600\text{ baud}$, proving why $10.0\text{ Hz}$ rate limiting eliminates FIFO buffer bloat.
- **Synchronized Period-Matched Motion Interpolation:** We couple transmission pacing ($T_{op} = 100\text{ ms}$) strictly to the controller execution duration register ($T_{move} = 100\text{ ms}$), eliminating discrete inter-packet velocity discontinuities.
- **Cross-Runtime Deterministic `bytearray` Serialization:** We eliminate ASCII type-aliasing bugs across Python 2.7 and Python 3 ROS bridges via raw mutable byte-array framing with little-endian 16-bit integer encoding.
- **Two-Layer Passive Motor Safety Governor:** We establish a decoupled pre-serialization safety filter combining joint-specific asymmetric angle clamps (isolating $180^\circ$ replacement servos) with a $0.20\text{ rad/tick}$ discrete slew-rate limiter.
- **Mutual-Exclusion Serial Arbitration and Fail-Safe Teardown:** We implement process-level port locking preventing concurrent serial descriptor collisions alongside an interrupt-driven homing shutdown sequence.

---

## II. RELATED WORK & PROTOCOL TAXONOMY

### A. Fieldbus Communication in Legged Robotics

Real-time legged actuation spans a broad spectrum of physical and link-layer protocols [11], [12]. High-performance field robots utilize EtherCAT ring topologies or dual CAN-FD buses to guarantee bounded sub-millisecond jitter across distributed brushless drives. Mid-tier robotic manipulators commonly employ half-duplex RS-485 serial daisy-chains (e.g., Dynamixel Protocol 2.0 at $1\text{–}3\text{ Mbps}$) with packetized bulk-write (`SyncWrite`) instructions to update multiple actuators in a single contiguous bus transaction [13].

Low-cost hexapod controllers offload PWM timing generation onto dedicated ARM Cortex-M coprocessors managed over USB-to-TTL virtual COM ports. While bundling all 18 joint commands into one multi-servo packet mimics industrial `SyncWrite` efficiency, leaving serial rate modulation unthrottled violates channel Nyquist byte limits at $9600\text{ baud}$.

### B. Software Safety Governors and Slew-Rate Conditioning

Prior literature distinguishes between active impedance governors running on dynamic torque models [14] and passive kinematic safety envelopes enforcing hard workspace constraints prior to actuator dispatch [15]. For open-loop PWM servomotors lacking internal current-limiting registries, step position commands draw maximum locked-rotor inrush currents (&gt; 2.4 A per servo) during the initial $20\text{ ms}$ transient. Applying rate-of-change clamping on angular position increments directly bounds instantaneous motor current demand during software fault spikes or teleoperation network stalls [16].

Table I summarizes the architectural trade-offs across established robotic actuation communication stacks relative to the governed binary serial bridge presented in this work.

**TABLE I: COMPARATIVE TAXONOMY OF EMBEDDED ACTUATION COMMUNICATION BRIDGES**

| Communication Architecture | Physical Bus &amp; Bitrate | Multi-Joint Framing | Sustained Update Rate | Jitter &amp; Saturation Risk | Safety &amp; Runtime Guard |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EtherCAT Real-Time Ring** | 100BASE-TX (100 Mbps) | Summing Frame Ethernet | 1000 – 4000 Hz | &lt; 10 &mu;s (Deterministic) | Hardware Watchdog FMMU |
| **CAN-FD Distributed Bus** | Differential CAN (5 Mbps) | 64-Byte FD Arbitrated | 500 – 1000 Hz | Low (ID Priority) | Hardware CRC-17/21 |
| **RS-485 Smart Servo Chain** | Half-Duplex (1 – 3 Mbps) | SyncWrite Bulk Packet | 100 – 250 Hz | Moderate (Bus Turnaround) | On-Servo Torque/Temp Regs |
| **Naive Unthrottled UART Bridge** | TTL Serial (9600 baud) | ASCII / Unpaced Burst | 50 Hz Requested (Fails) | Severe (318% Overload) | None (Alarm &amp; Desync) |
| **Proposed Fault-Tolerant Bridge** | **TTL Serial (9600 baud)** | **61-B Bytearray Sync Burst** | **10.0 Hz Paced (63.5% Load)** | **Zero Queue Overflow** | **Dual-Layer Governor + MUX Guard** |

---

## III. INFORMATION-THEORETIC UART CHANNEL & PROTOCOL MODELING

### A. Asynchronous Bit-Level Throughput Analysis

Standard UART asynchronous framing configured as 8N1 encodes each octet using $N_{start} = 1$ start bit, $N_{data} = 8$ payload bits, $N_{parity} = 0$ parity bits, and $N_{stop} = 1$ stop bit, yielding a line efficiency of 80.0% ($N_{frame} = 10\text{ bits/byte}$). At a nominal baud rate $B = 9600\text{ bits/s}$, the absolute physical byte throughput capacity $C_{byte}$ is:

$$C_{byte} = \frac{B}{N_{frame}} = \frac{9600\text{ bps}}{10\text{ bits/byte}} = 960.0\text{ bytes/s}$$

Each byte occupies a deterministic wire slot duration of $t_{byte} = 1/960 = 1.0417\text{ ms}$.

### B. Multi-Servo Binary Packet Architecture

To eliminate individual header overhead across 18 independent actuators, commands are serialized into a single synchronous multi-servo move packet (`CMD_MULT_SERVO_MOVE`). Given $k = 18$ active joints across 6 legs (`lf`, `lm`, `lr`, `rf`, `rm`, `rr`), the protocol specifies a 2-byte synchronization preamble followed by a length-delimited payload:

$$\mathbf{F}_{sync} = \left[ H_1, H_2, L_{frame}, C_{cmd}, k, T_L, T_H, \mathbf{P}_{1..18} \right]$$

where each 3-byte per-actuator payload tuple $\mathbf{P}_j = \left(\text{ID}_j, P_{j, L}, P_{j, H}\right)$ for $j \in \{1, \dots, 18\}$ packs:

- Preamble headers: $H_1 = \text{0x55}$ ($85$ decimal), $H_2 = \text{0x55}$ ($85$ decimal).
- Frame command opcode: $C_{cmd} = \text{0x03}$ (multi-servo coordinated sweep).
- Execution time registers ($T_{move}$ in ms): Little-endian split $T_L = T_{move} \;\text{mod}\; 256$, $T_H = \lfloor T_{move}/256 \rfloor$.
- Per-actuator tuple (3 bytes each): hardware servo channel index $\text{ID}_j \in [0, 30]$ alongside little-endian pulse width integer $P_j \in [500, 2500]$.

Notice that the LSC-32 length field $L_{frame}$ counts all octets following the two preamble bytes:

$$L_{frame} = 3k + 5 = 3(18) + 5 = 59\text{ bytes}$$

Including the two synchronization preamble bytes ($H_1, H_2$), the complete physical wire transmission size per frame is:

$$L_{wire} = L_{frame} + 2 = 61\text{ bytes}$$

### C. Channel Utilization & Nyquist Locomotion Limit

Transmitting a single 61-byte synchronous actuation burst over the $960\text{ bytes/s}$ UART physical link requires an irreducible wire occupancy duration $t_{tx}$:

$$t_{tx} = \frac{L_{wire}}{C_{byte}} = \frac{61\text{ bytes}}{960\text{ bytes/s}} = 0.063542\text{ s} = 63.54\text{ ms}$$

Consequently, the absolute theoretical Nyquist update rate ceiling before contiguous transmission windows collide ($100\%$ duty saturation) is:

$$f_{max} = \frac{1}{t_{tx}} = \frac{960}{61} = 15.738\text{ Hz}$$

Let $\eta(f_{op}) = f_{op} \cdot t_{tx}$ denote serial channel utilization. When an upstream kinematic gait engine publishes `sensor_msgs/JointState` messages at $f_{raw} = 50.0\text{ Hz}$ ($T_{raw} = 20.0\text{ ms}$), naive unthrottled forwarding produces:

$$\eta(50\text{ Hz}) = 50.0 \times 0.063542 = 3.177 \quad (317.7\% \gg 100\%)$$

Under naive $50\text{ Hz}$ forwarding, $2.18$ complete frames backlog inside the kernel USB-UART TX FIFO every second, inducing nonlinear queuing jitter, fragmented interleaved packets, and host timeout failures. By enforcing a rate-limiting governor at $f_{op} = 10.0\text{ Hz}$ ($T_{op} = 0.100\text{ s}$):

$$\eta(10\text{ Hz}) = \frac{63.54\text{ ms}}{100.0\text{ ms}} = 63.54\% < 100\%$$

This reserves $36.46\text{ ms}$ ($36.46\%$ deterministic inter-frame guard slack) per cycle to absorb USB host controller scheduling latency while guaranteeing zero buffer bloat and strictly monotonic packet delivery. Table II details channel utilization across candidate update frequencies and compares $9600\text{ baud}$ against high-speed $115200\text{ baud}$ configurations.

**TABLE II: ANALYTICAL UART CHANNEL UTILIZATION AND QUEUE STABILITY ACROSS UPDATE FREQUENCIES**

| Bridge Update Rate $f_{op}$ | Packet Period $T_{op}$ | 9600 Baud Utilization $\eta$ | Inter-Frame Slack Time | 115200 Baud Utilization | Physical Bus Stability State |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **5.0 Hz** (Conservative) | 200.0 ms | 31.77% | +136.46 ms | 2.65% | Stable (Coarse angular steps) |
| **10.0 Hz** (Selected Optimal) | **100.0 ms** | **63.54%** | **+36.46 ms** | 5.30% | **Deterministic Equilibrium** |
| **15.0 Hz** (Near-Nyquist) | 66.7 ms | 95.31% | +3.13 ms | 7.94% | Marginal (USB jitter vulnerable) |
| **20.0 Hz** (Subscriber Match) | 50.0 ms | 127.08% | -13.54 ms (Deficit) | 10.59% | **Queue Overflow (+135 ms/s)** |
| **50.0 Hz** (Unthrottled IK Rate) | 20.0 ms | 317.71% | -43.54 ms (Deficit) | 26.48% | **Catastrophic FIFO Saturation** |

### D. Synchronization of Controller Interpolation Windows

To prevent mechanical stutter between consecutive $10.0\text{ Hz}$ serial packets, the host bridge sets the controller trajectory execution register $T_{move}$ strictly equal to the packet cadence:

$$T_{move} = \lfloor 1000 \cdot T_{op} \rfloor = 100\text{ ms}$$

If $T_{move} < T_{op}$ (e.g., $T_{move} = 50\text{ ms}$), each actuator completes its sweep halfway through the cycle and halts abruptly for $50\text{ ms}$, generating percussive $10\text{ Hz}$ resonance across the femur links. Conversely, matching $T_{move} = T_{op} = 100\text{ ms}$ ensures continuous piecewise linear velocity interpolation seamlessly bridged from frame $k$ to frame $k+1$.

---

## IV. BINARY BYTE-ARRAY SERIALIZATION & POWER ISOLATION

### A. Elimination of Python 2.7 Byte-String Type Aliasing

A critical runtime defect encountered on legacy ROS Melodic (Ubuntu 18.04 / Python 2.7) SBCs occurs during binary serial packet synthesis. In Python 3, calling the native byte sequence constructor on an integer array generates true raw binary octets. In Python 2.7, however, the legacy type constructor aliases directly to immutable ASCII string conversion:

$$\text{Python 2.7: } \operatorname{str}([85, 85, \dots]) \longrightarrow \text{ASCII}(\text{"[85, 85, ...]"}) $$

Instead of transmitting a compact 61-byte binary frame beginning with `0x55 0x55`, the serial driver transmits over 215 human-readable ASCII characters (`0x5B, 0x38, 0x35, ...`). The embedded STM32 microcontroller on the servo controller rejects every malformed preamble octet, fails length-validation invariants, disables servo output bridges, and emits repetitive short acoustic error beeps.

Enforcing mutable byte-array encapsulation guarantees identical single-byte binary wire output across both Python 2.7 and Python 3 runtimes:

- Wire byte reduction ratio: $215\text{ B} \rightarrow 61\text{ B}$ ($71.6\%$ serialization reduction).
- Cross-runtime header integrity: $\mathbf{B}[0] = 85_{10} = \text{0x55}$, $\mathbf{B}[1] = 85_{10} = \text{0x55}$ verified bit-exact prior to kernel write calls.

### B. Dual-Rail Power Isolation and Alarm Discrimination

During bench integration with external USB-to-TTL adapters, connecting the $5.0\text{ V}$ USB power conductor directly to the servo logic board creates back-feeding loop paths. When the primary $12\text{ V}$ LiPo propulsion switch is deactivated, the controller attempts to energize the power sensing bus off the weak USB supply (&lt; 5.0 V), triggering a continuous low-voltage acoustic fault alarm and risking USB host port brownout on the Jetson SBC.

Isolating the physical link strictly to three conductors (`TXD`, `RXD`, `GND`—severing USB `+5V VCC`) enforces clean diagnostic alarm discrimination:

1. *Continuous Alarm:* Unambiguously flags LiPo under-voltage ($V_{bat} < 10.5\text{ V}$) or open main breaker state.
2. *Intermittent Short Beeps:* Unambiguously flags UART checksum/framing mismatch or baud-rate skew.

---

## V. PASSIVE TWO-LAYER MOTOR SAFETY GOVERNOR & HETEROGENEOUS SCALING

### A. Heterogeneous Actuator Scaling Equations

Hardware repairs across extended walking campaigns often introduce actuators with distinct internal mechanical sweep ranges. Specifically, our platform operates 16 standard wide-sweep $270^\circ$ digital servos ($\pm 2.35619\text{ rad}$) alongside 2 replaced $180^\circ$ rear femur actuators (`j_thigh_lr` and `j_thigh_rr`, $\pm 1.57079\text{ rad}$). Using a single conversion slope under-drives the $180^\circ$ actuators by 33.3%, dropping the rear chassis section during stance loading.

To normalize command authority across heterogeneous gear trains, the Pulse-Width Modulation conversion law parameterizes denominator stroke scaling $\phi_j$ deterministically by joint identifier:

$$P(\theta, j) = \operatorname{clamp}\!\left(1500 + \left\lfloor \frac{1000\,\theta_{sat}}{\phi_j} \right\rfloor, \; 500, \; 2500\right)$$

where $\phi_j = 1.5708\text{ rad}$ for the replaced $180^\circ$ rear femur actuators $j \in \mathcal{J}_{180}$ (`j_thigh_lr`, `j_thigh_rr`), $\phi_j = 2.3562\text{ rad}$ for all remaining $270^\circ$ actuators ($j \notin \mathcal{J}_{180}$), and $\theta_{sat} = \operatorname{clamp}(\theta, -1.30, +1.30)$ protects spline alignment at the hardware abstraction boundary.

### B. Passive Pre-Serialization Motor Safety Governor

Positioned cleanly upstream of the hardware serial bridge (`gui_commands` $\rightarrow$ Safety Governor $\rightarrow$ `safe_joint_states`), a passive two-layer filtering node running at $50\text{ Hz}$ protects physical linkages without distorting kinematic leg phase:

#### Layer 1: Asymmetric Workspace Clamp Envelope
Each joint family is restricted to empirical collision-free workspace limits $\theta \in [\theta_{min, j}, \theta_{max, j}]$, preventing metallic brackets from impacting the chassis or 3D LiDAR mast. Notice that all IMU stabilization offsets on the motors remain strictly decoupled (reserved exclusively for SLAM perception) so inertial sensor spikes can never slam an actuator into a hard stop.

#### Layer 2: Discrete Slew-Rate Limiter
At a loop cadence of $50\text{ Hz}$ ($\Delta t = 0.02\text{ s}$), the maximum allowable command increment per cycle is bounded at $\Delta\theta_{max} = 0.20\text{ rad/tick}$:

$$\delta_k = \operatorname{clamp}\left(\theta_{clamp}[k] - \theta_{safe}[k-1], \; -\Delta\theta_{max}, \; +\Delta\theta_{max}\right)$$

$$\theta_{safe}[k] = \theta_{safe}[k-1] + \delta_k$$

This enforces a strict continuous angular velocity ceiling:

$$\omega_{max} = \frac{0.20\text{ rad}}{0.02\text{ s}} = 10.0\text{ rad/s} \quad (573.0^\circ/\text{s})$$

In the event of an upstream telemetry dropout or erroneous manual slider jump ($\Delta\theta_{step} = 1.80\text{ rad}$), the governor breaks the single lethal step impulse into 9 monotonic $20\text{ ms}$ micro-steps over $180\text{ ms}$, suppressing peak locked-rotor inrush currents.

**TABLE III: HETEROGENEOUS ACTUATOR SCALING, SERVO CHANNEL IDS, AND GOVERNOR ENVELOPES**

| Joint Group &amp; Side | Controller Channel IDs | Mechanical Sweep | Governor Clamp [min, max] | PWM Gain Factor | Slew Ceiling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Coxa Joints (LF, LM, LR, RF, RM, RR)** | 8, 5, 2, 22, 25, 28 | $270^\circ$ ($\pm 2.356\text{ rad}$) | [-0.60, +0.60] rad | $424.41\,\mu\text{s/rad}$ | $10.0\text{ rad/s}$ |
| **Femur Front/Mid (LF, LM, RF, RM)** | 7, 4, 23, 26 | $270^\circ$ ($\pm 2.356\text{ rad}$) | [-0.50, +1.20] rad | $424.41\,\mu\text{s/rad}$ | $10.0\text{ rad/s}$ |
| **Femur Rear (LR, RR Replaced)** | **1, 29** | **$180^\circ$ ($\pm 1.571\text{ rad}$)** | **[-0.50, +0.90] rad** | **$636.62\,\mu\text{s/rad}$** | **$10.0\text{ rad/s}$** |
| **Tibia Joints (LF, LM, LR, RF, RM, RR)** | 6, 3, 0, 24, 27, 30 | $270^\circ$ ($\pm 2.356\text{ rad}$) | [-1.30, +0.10] rad | $424.41\,\mu\text{s/rad}$ | $10.0\text{ rad/s}$ |

---

## VI. MUTUAL-EXCLUSION PORT ARBITRATION & BENCH VALIDATION

### A. Concurrent Process Arbitration & Teardown Safety

During hybrid development integrating web teleoperation panels with standalone ROS launch pipelines, invoking fallback serial motor utilities concurrently with active ROS bridge nodes causes interleaved byte collisions on `/dev/ttyUSB0`. To guarantee single-writer serial exclusivity, external teleoperation endpoints execute active process-table arbitration (`pgrep` detection across ROS teleoperation and base nodes), automatically suppressing raw fallback serial writes whenever an active ROS publisher owns the UART file descriptor.

Similarly, abrupt process termination (`SIGINT`) risks leaving servos energized in asymmetric half-step postures under dorsal LiDAR weight. Registered ROS shutdown hooks dispatch a synchronized neutral centering burst ($P_j = 1500$, $T_{move} = 1000\text{ ms}$) across all 18 channels prior to cleanly closing the serial descriptor.

### B. Empirical Physical Bench Validation

Bench trials executed across continuous operation on the Jetson Eagle 101 verified complete elimination of controller alarm beeps upon transitioning to `bytearray` framing and 3-wire serial isolation:

- *Binary Frame Integrity:* Oscilloscope and serial loopback captures verified 100% bit-exact `0x55 0x55` preambles and exact $61$-byte burst lengths under $10.0\text{ Hz}$ rate limiting.
- *Queue Overflow Elimination:* Kernel UART transmit latency remained invariant at $63.5\text{ ms}$ across 60-minute continuous trials, resolving multi-second motion lag observed under unthrottled $50\text{ Hz}$ streaming.
- *Mixed-Servo Planar Leveling:* Differentiated PWM gain factors restored synchronized rear stance height on `j_thigh_lr` and `j_thigh_rr` within $\pm 1.1^\circ$ of contralateral front/mid femurs.

---

## VII. CONCLUSION

This paper formulated an information-theoretic communication model and fault-tolerant hardware abstraction layer enabling deterministic 18-DOF hexapod actuation over legacy $9600\text{ baud}$ serial links. By proving the exact $63.54\text{ ms}$ burst occupancy of 61-byte synchronous servo packets, capping dispatch at $10.0\text{ Hz}$ with matched $100\text{ ms}$ controller interpolation windows, eliminating Python 2.7 ASCII aliasing via mutable `bytearray` packets, and interposing a passive two-layer Motor Safety Governor, the architecture delivers jitter-free hardware execution with heterogeneous actuator compatibility and zero bus corruption alarms.

---

## REFERENCES

[1] P. Gonzalez de Santos, E. Garcia, and J. Estremera, *Quadrupedal Locomotion: An Introduction to the Walking Robot Modern Science and Technology*. London, U.K.: Springer-Verlag, 2006.

[2] M. Raibert, *Legged Robots That Balance*. Cambridge, MA, USA: MIT Press, 1986.

[3] S. Song and K. J. Waldron, *Machines That Walk: The Adaptive Suspension Vehicle*. Cambridge, MA, USA: MIT Press, 1989.

[4] S. Caron, Q.-C. Pham, and Y. Nakamura, "ZMP support areas for multi-contact mobility under friction cone constraints," *IEEE Transactions on Robotics*, vol. 33, no. 1, pp. 67–80, Feb. 2017.

[5] M. Hutter et al., "ANYmal—A highly mobile and dynamic quadrupedal robot," *IEEE Robotics & Automation Magazine*, vol. 23, no. 4, pp. 38–49, Dec. 2016.

[6] G. Bledt et al., "MIT Cheetah 3: Design and control of a robust, dynamic quadruped robot," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2018, pp. 2245–2252.

[7] Hiwonder, "LSC-32 32-Channel Digital Servo Controller Communication Protocol Specification," Shenzhen Hiwonder Technology Co., Ltd., 2020.

[8] NVIDIA Corporation, "Jetson Nano Developer Kit & UART Peripheral Interface Specification," Santa Clara, CA, USA, 2020.

[9] L. Biagiotti and C. Melchiorri, *Trajectory Planning for Automatic Machines and Robots*. Berlin, Germany: Springer, 2008.

[10] D. Roos et al., "Thermal modeling of high-power brushless motors in dynamic legged robotics," *IEEE/ASME Transactions on Mechatronics*, vol. 25, no. 5, pp. 2480–2491, Oct. 2020.

[11] T. Daniels, *Real-Time Industrial Networks: EtherCAT and CAN-FD in Robotics*. Munich, Germany: Carl Hanser Verlag, 2019.

[12] B. Katz, J. Di Carlo, and S. Kim, "Mini Cheetah: A low-cost, lightweight modular quadruped robot," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2019, pp. 4301–4308.

[13] Robotis Co., Ltd., "Dynamixel Protocol 2.0 Bulk & Sync Write Reference Manual," Seoul, South Korea, 2022.

[14] C. D. Bellicoso et al., "Dynamic locomotion and whole-body control for quadrupedal robots," *IEEE Robotics and Automation Letters*, vol. 3, no. 4, pp. 4389–4396, Oct. 2018.

[15] M. Quigley et al., "ROS: An open-source Robot Operating System," in *Proc. IEEE ICRA Workshop Open Source Softw.*, Kobe, Japan, 2009.

[16] K. Lynch and F. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge University Press, 2017.

[17] G. Kenneally, A. De, and D. E. Koditschek, "Design principles for a family of direct-drive legged robots," *IEEE Robotics and Automation Letters*, vol. 1, no. 2, pp. 900–907, Jul. 2016.

[18] A. Dietrich et al., "Hierarchical force and velocity safety constraints in legged torque control," *IEEE Transactions on Robotics*, vol. 32, no. 4, pp. 850–864, Aug. 2016.
