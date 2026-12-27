# Retrofitting Mixed COTS Servomotors into Closed-Loop Industrial Collaborators: From Wiper Taps and 9600-Baud Guards to OPC-UA Workflows

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*NIMS Institute of Engineering and Technology, NIMS University Rajasthan, Jaipur, India*

---

***Overview***—**Transitioning a commodity 18-DOF hexapod from hobbyist open-loop actuators to an industrial cyber-physical node demands deterministic feedback, fault-tolerant serial bridging, and secure automation integration. Rather than discarding affordable servos for multi-thousand-dollar fieldbus drives, this engineering blueprint explains how four targeted hardware-software upgrades bridge the industrial gap: (1) tapping internal $10\text{ k}\Omega$ servo potentiometers through a `TCA9548A` + six `ADS1115` 16-bit I2C matrix with second-order polynomial calibration and sub-40 ms stall reflexes; (2) taming $9600\text{ baud}$ UART packet saturation via $10.0\text{ Hz}$ 61-byte `bytearray` pacing and Python 2/3 compatibility; (3) protecting repaired mixed $270^\circ$/$180^\circ$ joints behind a $50\text{ Hz}$ passive slew governor and quintic Hermite filtering; and (4) uniting JWT web diagnostics, process-table serial mutex locks, pin-fenced OPC-UA `[20, 30]` PLC registers, and visual workflow automation.**

***Key Topics***—**Hardware retrofitting, I2C multiplexing, UART pacing, Python 2/3 serialization, Safety Governor, OPC-UA PLC bridging.**

---

## I. INTRODUCTION

Every low-cost legged robotics team eventually hits the "open-loop wall." Commodity digital PWM servos provide generous stall torque ($1.96\text{ N}\cdot\text{m}$) at fraction-of-a-percent cost relative to closed-loop industrial drives, yet reveal nothing back to the computer. A caught leg keeps drawing $2.5\text{ A}$ until gears melt. Meanwhile, connecting a mixed bag of legacy ROS Melodic scripts, field-replaced $180^\circ$ repair servos alongside stock $270^\circ$ units, $9600\text{ baud}$ serial controllers, and external enterprise Siemens PLC tools quickly invites serial collisions and silent protocol crashes.

Rather than rewriting everything on custom PCBs, we designed modular, reproducible engineering layers around stock off-the-shelf components (`TCA9548A`, `ADS1115`, `Hiwonder LSC-32`) and verified software guards (Table I).

**TABLE I: RETROFIT HARDWARE, PROTOCOL FIXES, AND SUPERVISORY INTERLOCK SUMMARY**

| Engineering Barrier | Legacy / Naive Pitfall | Deployed Hardware / Software Fix | Verified Metric |
| :--- | :--- | :--- | :--- |
| **18-Joint Feedback & I2C Clash** | Single-bus address cap (`0x48–0x4B`), blind PWM | **`TCA9548A` (`0x70`) + 6x `ADS1115` + 2nd OLS** | **20.0 Hz ($42.5\text{ ms}$), $\pm 0.14^\circ$** |
| **Legacy ROS UART Alarms** | Python 2.7 `bytes` expands `215 B`; $50\text{ Hz}$ FIFO choke | **`bytearray` (`61 B`) @ $10.0\text{ Hz}$, 3-Wire No-+5V** | **63.54% Bus Equilibrium, Zero Beeps** |
| **Startup Jerk & Mixed Repairs** | Instantaneous steps; $270^\circ$ gain sags $180^\circ$ rear hips | **Hermite $s_5$ + IIR + Mixed Governor (`0.20 rad/tk`)** | **-21.1 dB @ 10 Hz, Level Stance** |
| **Factory PLC & Serial Races** | Direct web serial collision; raw GPIO hazard | **`pgrep` Mutex + OPC-UA Fence ($20\le p \le 30$)** | **Siemens PLCSIM Ready (`3.03 GiB`)** |

---

## II. MULTIPLEXED 16-BIT ACQUISITION WITHOUT BUS COLLISIONS

Internal servo control PCBs already contain a linear rotary potentiometer voltage tracking horn position cleanly across `[0.080 V, 3.013 V]`. Soldering a thin 30 AWG wire directly onto the center wiper pad and routing it through a 1 mm milled notch preserves mechanical envelopes while yielding live position potential. Isolating a $6.60\text{ V}$ high-current buck bus for servo motors from a clean $5.0\text{ V}$ compute/ADC rail joined at a single star ground keeps analog ripple below $2.5\text{ mV}_{\text{pp}}$.

To read all 18 taps without I2C address collisions or trace capacitance bloat ($>400\text{ pF}$), a `TCA9548A` 8-channel multiplexer (`0x70`) feeds six identical `ADS1115` modules (`0x48`) assigned individually to channels `0, 1, 2, 5, 6, 7` (Coxa=`AIN0`, Femur=`AIN1`, Tibia=`AIN2`). Sampling at $860\text{ SPS}$ ($\pm 4.096\text{ V}$ FSR = $125.0\,\mu\text{V/count}$) sweeps all 6 legs cleanly inside $42.5\text{ ms}$, sustaining $20.0\text{ Hz}$ closed-loop telemetry and overlaying real hardware angles onto Gazebo simulation controllers via $\mathcal{Q}_{zero} \triangleleft \mathcal{Q}_{sim} \triangleleft \mathcal{Q}_{phys}$. Second-order polynomial curves ($R^2 \ge 0.9989$) reduce error to $\pm 0.14^\circ$, while tracking lags $\Delta q_i \ge 0.120\text{ rad}$ cut stall currents from $2.48\text{ A}$ down to $0.11\text{ A}$ in under $40\text{ ms}$ (Fig. 1).

![Fig. 1. Polynomial potentiometer calibration accuracy (MAE 0.071 deg) and sub-40 ms obstacle stall reflex protection response.](../figures/fig4_proprioceptive_i2c_calibration.png)

---

## III. TAMING 9600-BAUD BOTTLENECKS & MIXED ACTUATORS

A surprising silent failure on older ROS Melodic (Python 2.7) hosts occurs in binary UART bridges: calling `bytes([0x55, 0x55, ...])` returns ASCII text `"[85, 85, ...]"` ($>215$ characters) rather than raw binary bytes, triggering continuous STM32 frame error beeps on the LSC-32 board. Switching strictly to `bytearray` restores deterministic 61-byte synchronous frames (`-71.6%` overhead).

Even with binary encoding, bandwidth arithmetic sets a hard speed limit. At $9600\text{ bps}$ ($960.0\text{ B/s}$), sending 61 bytes consumes $63.54\text{ ms}$ of unbroken wire time—imposing an unyielding **$15.738\text{ Hz}$ Nyquist ceiling** (Fig. 2a). Forwarding $50.0\text{ Hz}$ gait messages floods kernel TX FIFOs at **317.7% utilization**. Enforcing a deterministic $10.0\text{ Hz}$ rate limiter (`63.54%` occupancy, $36.46\text{ ms}$ guard slack) matched exactly to `move_time = 100 ms` eliminates stutter. Meanwhile, severing the USB-TTL `+5V` VCC conductor removes phantom low-voltage board alarms when the main 12 V LiPo breaker opens.

Above the wire, a $50.0\text{ Hz}$ **Passive Motor Safety Governor** safeguards mixed field hardware: replaced $180^\circ$ rear femurs (`j_thigh_lr`, `j_thigh_rr`) apply tighter $[-0.5, +0.9]\text{ rad}$ clamps and $636.62\,\mu\text{s/rad}$ gain (`1.5708` divisor vs. `2.3562` for $270^\circ$ units), preventing rear chassis sag, while a $0.20\text{ rad/tick}$ slew filter breaks accidental step jumps into smooth $20\text{ ms}$ increments. Pairing Quintic Hermite $s_5(\tau)$ lifts with cascaded IIR filtering ($\alpha_v=0.100$, $\alpha_q=0.500$) eliminates boundary shocks and cuts $10\text{ Hz}$ structural wobble by $>21\text{ dB}$ (Fig. 2b–c).

![Fig. 2. 9600-baud bus utilization saturation curve, Hermite S5 zero-boundary acceleration profile, and cascaded IIR attenuation.](../figures/fig5_uart_bandwidth_hermite_filters.png)

---

## IV. FACTORY FLOOR READINESS: OPC-UA GUARDS & SWARMY DAGS

Industrial integration runs natively on the Jetson inside `3.03 GiB` RAM alongside SLAM (Fig. 3, Table II):

- **Express Web Portal & `pgrep` Mutex (`port 3001`):** Restores stripped `systemd` POSIX paths, guards endpoints with 10-round `bcrypt` + `HS256` JWT tokens, serves on-demand `.pgm -> .png` map renders and 44.1 kHz `ffmpeg` TTS prompts, and executes `pgrep` checks across active ROS drivers (`web_teleop_bridge`, `spider_base_node`) so emergency web buttons never collide over `/dev/ttyUSB0`.
- **Pin-Fenced `SpiderAMR` OPC-UA Server (`port 4840`):** Syncs read-only telemetry (`PositionX`, `PositionY`, `Status`, `TaskProgress`) directly to Siemens PLCSIM clients while gating writable edge-cleared triggers (`TriggerMove`, `TriggerTask`, `TriggerIO`) and silently dropping unsafe GPIO writes outside $20 \le \text{IOPin} \le 30$.
- **`Swarmy Studio` DAG Workflows:** Operators wire `START_FLOW`, `go_to_place`, `wait_time`, `LocationAck`, `ConveyorUnlock`, and `announce` blocks with explicit `success`/`failure` branching without modifying Python launch files.

![Fig. 3. End-to-end SpiderAMR OPC-UA bridge, pgrep serial mutex guard, and Swarmy Studio DAG workflow execution pipeline.](../figures/fig7_opcua_swarmy_supervisor.png)

**TABLE II: SUPERVISORY PORTS, AUTHENTICATION MECHANISMS, AND CONCURRENCY LOCKS**

| Component | Network / Port | Authentication & Safety Gate | Downstream Function |
| :--- | :---: | :--- | :--- |
| **Express Supervisor** | TCP `3001` | 10-round `bcrypt` + 24h `JWT`, `pgrep` Lock | Web SPA, Telemetry, Safe Fallback |
| **`SpiderAMR` OPC-UA** | TCP `4840` | Read-Only Pose/Status + Fence $[20, 30]$ | Siemens PLCSIM Navigation & IO |
| **`Swarmy Studio` Engine** | REST -> JSON DAG | Typed Edge `success`/`failure` Routing | Autonomous Conveyor / Voice Flows |

---

## V. CONCLUSION

By pairing clean 16-bit potentiometer multiplexing with strict $10.0\text{ Hz}$ binary UART pacing, mixed $180^\circ$/$270^\circ$ safety governors, Hermite/IIR motion conditioning, and pin-fenced OPC-UA orchestration, open-loop commodity robotics transforms smoothly into reliable, factory-compliant autonomy.

---

## REFERENCES

[1] Hiwonder, "LSC-32 32-Channel Digital Servo Controller Communication Manual," Shenzhen, China, 2020.

[2] Texas Instruments, "ADS1115 16-Bit ADC & TCA9548A I2C Multiplexer Datasheets," Dallas, TX, 2019.

[3] NXP Semiconductors, "UM10204: I2C-Bus Fast-Mode Capacitance & Multiplexing," 2021.

[4] OPC Foundation, *OPC Unified Architecture Specification (IEC 62541)*, Scottsdale, AZ, 2020.

[5] P. Priller et al., "Bridging OPC UA and ROS for smart factory mobile robotics," in *Proc. IEEE ETFA*, 2020.

[6] H. Haskamp et al., "Modular middleware connecting PLCs and AGVs over OPC-UA," *IEEE Trans. Ind. Informatics*, vol. 16, no. 4, 2020.

[7] L. Biagiotti and C. Melchiorri, *Trajectory Planning for Automatic Machines and Robots*. Springer, 2008.

[8] A. V. Oppenheim and R. W. Schafer, *Discrete-Time Signal Processing*, 3rd ed. Prentice Hall, 2009.

[9] M. Jones et al., "JSON Web Token (JWT)," IETF RFC 7519, May 2015.

[10] D. Harel, "Statecharts: A visual formalism for complex systems," *Sci. Comput. Program.*, vol. 8, no. 3, 1987.

[11] M. Quigley et al., "ROS: An open-source Robot Operating System," in *Proc. IEEE ICRA Workshop*, 2009.

[12] L. Geretti et al., "Formal safety envelopes and I/O partitioning in cyber-physical manipulators," *IEEE Trans. HMS*, 2022.
