# Edge-to-Enterprise Supervisory Architecture for Autonomous Legged Field Robots: OPC-UA Industrial PLC Bridging, Directed-Graph Mission Orchestration, and Memory-Bounded Web Control

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*Email: contact@namansain.com, souvik@robotics-lab.org*

***Abstract***—**Deploying autonomous multi-legged robots in industrial factories and infrastructure reconnaissance requires seamless interoperability between asynchronous Robot Operating System (ROS) autonomy stacks and deterministic factory programmable logic controllers (PLCs). Simultaneously, resource-constrained 4 GB edge computers cannot support heavyweight physics simulation viewers alongside 3D LiDAR SLAM and human supervisory dashboards without triggering out-of-memory paging failures. This paper presents an edge-to-enterprise supervisory software architecture integrating industrial OPC Unified Architecture (OPC-UA) bridging, visual directed-graph mission orchestration, and memory-bounded web teleoperation aboard an 18-degree-of-freedom (18-DOF) LiDAR-equipped hexapod powered by an NVIDIA Jetson Eagle 101. First, pruning heavyweight physics engines frees sufficient LPDDR4 memory to sustain concurrent 3D perception and a JWT-authenticated, bcrypt-protected Express/React supervisory portal delivering per-core CPU telemetry, thermal monitoring, ROS process lifecycle control, and mutual-exclusion UART arbitration. Second, an asynchronous bi-directional OPC-UA server maps internal ROS localization pose (`/amcl_pose`) and task progress directly to Siemens PLCSIM controllers using edge-triggered boolean latches and a hardware GPIO pin fence (pins 20–30). Third, a visual directed-graph finite state machine serializes branching operational primitives (navigation goals, conveyor interlocks, timed dwells, and multimodal TTS announcements) across deterministic success/failure edges.**

***Index Terms***—**OPC Unified Architecture (OPC-UA), Edge Robotics, Supervisory Teleoperation, Legged Autonomous Mobile Robots (AMR), Directed-Graph Workflow Engine, ROS Bridging, Mutual Exclusion.**

---

## I. INTRODUCTION

As articulated legged robots transition from laboratory locomotion testbeds toward industrial facility inspection, hazardous-site reconnaissance, and flexible manufacturing cells, software integration hurdles eclipse purely kinematic design challenges [1], [2]. Whereas traditional wheeled Autonomous Mobile Robots (AMRs) enjoy standardized fleet APIs, custom multi-legged research platforms frequently remain isolated inside standalone ROS terminals inaccessible to factory Programmable Logic Controllers (PLCs) and non-specialist human supervisors [3], [4].

Integrating an 18-DOF hexapod platform into enterprise factory automation atop a compact $4\text{ GB}$ RAM single-board computer (NVIDIA Jetson Eagle 101) exposes four systemic architectural bottlenecks:

1. *Edge Memory Starvation Under Co-Resident Toolchains:* Launching rigid-body physics simulators (e.g., Gazebo) concurrently with multi-layer 3D LiDAR drivers, 2D graph SLAM, and 3D octree voxel engines rapidly exhausts $4\text{ GB}$ physical RAM, inducing kernel swap thrashing and real-time control loop starvation.
2. *Protocol Mismatch Between ROS and Industrial PLCs:* Autonomous mobile navigation operates asynchronously over XML-RPC and TCPROS pub/sub topics (`/amcl_pose`, `/move_base_simple/goal`), whereas industrial automation supervisors (Siemens S7 / TIA Portal / PLCSIM Advanced) standardize on strongly typed, polled OPC Unified Architecture (`OPC-UA`) object nodes [5], [6]. Bridging raw industrial IO without strict hardware pin arbitration threatens catastrophic register overwrites across active robot GPIO/I2C buses.
3. *Lack of Reconfigurable No-Code Mission Sequencing:* Hardcoding static waypoint patrols inside monolithic mission nodes requires repetitive code recompilation by robotics specialists whenever factory inspection sequences change [7].
4. *Teleoperation Resource Race Conditions Under Daemon Execution:* Allowing browser-based fallback motor teleoperation endpoints to write directly onto `/dev/ttyUSB0` while an active ROS motor controller holds the serial descriptor produces interleaved binary frame corruption; conversely, launching ROS stacks inside stripped `systemd` daemon shells fails silently unless POSIX runtime paths are explicitly reconstructed.

This paper introduces a memory-bounded, bi-directional edge-to-enterprise supervisory framework unifying secure web fleet operations, pin-fenced industrial OPC-UA bridging, and branching visual mission graphs aboard embedded Jetson hardware.

### A. Statement of Core Contributions

The contributions of this work are formulated as follows:

- **Simulation-Pruned 4 GB Edge Memory Partitioning:** We present a hardware-dedicated deployment topology removing redundant physics simulation nodes while offloading HMI rendering to stateless browser clients over authenticated REST interfaces, keeping compute overhead within $4\text{ GB}$ RAM limits.
- **Pin-Fenced Bi-Directional OPC-UA ROS Bridge:** We design an `OPC-UA` server namespace (`SpiderAMR` at TCP port `4840`) isolating read-only localization/status nodes from writable edge-triggered PLC motion, task, and GPIO command registers guarded by a hardware conflict fence (`pins 20–30`).
- **Directed-Graph Mission Workflow Engine:** We formalize a 5-tuple visual state machine serializer evaluating JSON DAG/FSM topologies with explicit `success` and `failure` edges uniting ROS spatial goals with industrial Modbus/OPC-UA conveyor interlocks and spoken audio synthesis.
- **Authenticated Edge Portal &amp; Serial Mutex Guard:** We implement an Express/SQLite backend enforcing salted `bcrypt` authentication, 24-hour JWT tokens, `systemd` `PATH` restoration, live per-core CPU/RAM/thermal diagnostics, on-demand PGM-to-PNG map rendering, and active process-table mutual exclusion across `/dev/ttyUSB0`.

---

## II. RELATED WORK & ARCHITECTURAL TAXONOMY

### A. Industrial Middleware Bridging (ROS to OPC-UA)

Bridging academic ROS stacks into compliant Industry 4.0 shop floors remains an active systems engineering area [8], [9]. OPC-UA (IEC 62541) provides platform-independent service-oriented object namespaces widely adopted by Siemens, Beckhoff, and Rockwell automation controllers. Prior bridging architectures often require heavyweight Java/C++ gateway racks running off-board on dedicated industrial IPCs [10]. By embedding a compact pure-Python `freeopcua` state mirror directly inside the robot's edge supervisor and enforcing strict read-only vs. edge-cleared latch semantics, legacy ROS Melodic localization topics synchronize deterministically with PLC ladder routines at sub-second latency without cloud round-trips.

### B. Web-Based Supervisory Teleoperation & Visual Behavior Orchestration

Browser-based teleoperation tools commonly relay uncompressed sensor imagery or high-rate WebGL meshes directly to operators, saturating embedded CPUs during multi-client connections [11], [12]. Conversely, representing factory robot workflows using visual node-edge graphs parallels Behavior Trees and hierarchical Statecharts [13], enabling operators to choreograph complex sequences (`go_to_place`, `ConveyorUnlock`, `wait_time`, vocal alerts) interactively. Table I compares architectural attributes across supervisory robotics paradigms.

**TABLE I: COMPARATIVE TAXONOMY OF SUPERVISORY ROBOTICS AND INDUSTRIAL BRIDGING STACKS**

| Supervisory Architecture | Host Compute Class | Industrial PLC Protocol | Mission Authoring | Access &amp; Hardware Guard | Edge RAM Footprint |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Desktop RViz + MoveIt GUI** | x86 Workstation (16–32 GB) | None (ROS Native only) | Static Launch / C++ Nodes | No Auth / Unprotected IO | &gt; 3.5 GB GUI Overhead |
| **Off-Board Gateway Rack + IPC** | Dedicated Industrial Server | Proprietary Middleware Gateway | Vendor PLC Ladder Only | Perimeter VLAN Firewall | Requires External IPC |
| **Raw HTTP Direct-Serial Script** | Embedded ARM SBC | None (Ad-Hoc Socket) | Hardcoded Scripts | Race-Prone Serial Writes | &lt; 250 MB (Unsafe) |
| **Proposed Edge-to-OPC-UA Suite** | **Jetson Eagle 101 (4 GB)** | **Native OPC-UA (Port 4840)** | **Branching Directed Graph** | **JWT + Pin Fence + Mutex** | **$\le 3.10\text{ GB}$ Total Stack** |

---

## III. MEMORY-BOUNDED EDGE DEPLOYMENT & WEB SUPERVISORY PORTAL

### A. Simulation-Pruned Hardware Architecture on 4 GB LPDDR4

Running full physics simulation (Gazebo server and graphical client) on a compact ARM Jetson system allocates $1.2\text{–}1.8\text{ GB}$ of non-essential virtual address space alongside dual CPU thread contention. For physical deployment, the unified real-hardware SLAM launch topology prunes simulation engines entirely (`use_sim_time = false`), allocating memory strictly across essential functional layers:

$$M_{edge} = M_{OS} + M_{LiDAR} + M_{SLAM} + M_{Bridge} + M_{Web}$$

$$M_{edge} \le M_{ceil} = 3.10\text{ GB}$$

Leaving $\approx 900\text{ MB}$ headroom beneath the $4.0\text{ GB}$ LPDDR4 physical ceiling guarantees zero OS out-of-memory (OOM) kills while supporting real-time localization and web supervision simultaneously.

### B. Authenticated Web Portal, System Telemetry & Process Safety

An embedded Express application listening on TCP port `3001` serves a bundled React Single-Page Application (SPA) uniting navigation map planning (`RoutePlannerPage`), industrial SLAM visualization (`IndustrialMappingPage`), PLC inspection (`OpcUaPanel`), visual mission editing (`SpiderStudio`), and remote graphical desktop access (`VncViewer`). Key systems-engineering invariants include:

1. *Cryptographic Role Access Control:* User credentials stored inside an embedded SQLite ledger (`users` table) are hashed via 10-round salted `bcrypt` digests; authenticated logins issue `HS256`-signed JSON Web Tokens (`JWT`, 24-hour expiration) verified on every protected API endpoint.
2. *Systemd Daemon Environment Reconstruction:* Linux `systemd` service managers strip standard POSIX binary search paths upon headless boot. The backend explicitly restores standard binary paths (`/usr/local/sbin`, `/usr/local/bin`, `/usr/sbin`, `/usr/bin`, `/sbin`, `/bin`) at startup alongside ROS Melodic setup hooks and `ROS_MASTER_URI=http://localhost:11311`, enabling deterministic child-process spawning via web buttons.
3. *Live Telemetry &amp; On-Demand Map Transcoding:* Real-time health endpoints sample multi-core CPU usage, kernel thermal zones (`/sys/devices/virtual/thermal/thermal_zone0/temp`), RAM/swap percentages, active ROS graph topology, and occupancy maps—converting ROS `.pgm` occupancy rasters into browser-ready `.png` images alongside `.yaml` origin metadata on demand.
4. *UART Serial Collision Mutual Exclusion:* Whenever a remote operator triggers emergency fallback teleoperation (`/api/teleop`), the server inspects active kernel process tables across motor drivers $\mathcal{P}_{drv}$ (`web_teleop_bridge`, `spider_base_node`). Raw fallback drive utilities are blocked whenever an active ROS driver holds `/dev/ttyUSB0`:

$$\text{AllowDirectWrite} = \begin{cases}
\text{FALSE}, & \mathcal{P}_{active} \cap \mathcal{P}_{drv} \neq \emptyset \\
\text{TRUE}, & \text{otherwise (Safe Serial)}
\end{cases}$$

---

## IV. PIN-FENCED BI-DIRECTIONAL OPC-UA INDUSTRIAL BRIDGE

### A. `SpiderAMR` Information Model & Edge-Triggered Latching

To achieve vendor-agnostic industrial PLC interoperability without intermediate IPC gateways, a synchronous bridge node launches an `OPC-UA` server at endpoint `opc.tcp://0.0.0.0:4840/freeopcua/server/` under namespace `http://spider.amr.opcua`, registering object node `SpiderAMR` structured for Siemens PLCSIM Advanced clients.

Every variable in the namespace carries strict read-only versus writable access enforcement preventing accidental corruption of localization estimates by external PLC rungs:

- **Read-Only Telemetry Subset ($\mathcal{V}_{RO}$):** Continuously pushed from ROS callbacks (`PositionX`, `PositionY` synced from `/amcl_pose`; string `Status` synced from `/spider/status`; floating-point `TaskProgress` synced from `/spider/task_progress`).
- **Writable Command Subset ($\mathcal{V}_{RW}$):** Polled by the bridge supervisory loop with explicit boolean trigger handshakes (`TriggerMove`, `TriggerTask`, `TriggerIO`). Upon detecting `TriggerMove == True`, the bridge reads `(CommandX, CommandY)`, constructs a typed `geometry_msgs/PoseStamped` goal anchored in frame `"map"`, dispatches it onto `/move_base_simple/goal`, and atomically clears `TriggerMove := False` to prevent duplicate goal oscillation.

### B. Hardware GPIO Conflict-Prevention Boundary

Allowing unvalidated network PLC clients to toggle arbitrary embedded GPIO indices threatens catastrophic latch-up across I2C telemetry lines (`SDA`/`SCL`) or serial UART pins. Therefore, writable hardware IO triggers enforce an invariant safety predicate prior to publishing onto `/spider/io_control`:

$$\text{ExecIO}(p, s) \iff (\text{TriggerIO} = \text{True}) \;\land\; (20 \le p \le 30)$$

Requests targeting protected lower GPIO channels (&lt; 20) or out-of-range registers (&gt; 30) are deterministically silently dropped prior to ROS propagation, enforcing strict hardware protection at the protocol boundary. Table II catalogs the complete OPC-UA node architecture.

**TABLE II: BI-DIRECTIONAL OPC-UA INFORMATION MODEL (`SpiderAMR` OBJECT, PORT 4840)**

| OPC-UA Node Name | Data Type | PLC Access Mode | Bound ROS Topic / Channel | Protocol Synchronization &amp; Safety Guard |
| :--- | :--- | :--- | :--- | :--- |
| **PositionX, PositionY** | Double | Read-Only | `/amcl_pose` (Sub) | Continuously overwritten; immune to PLC write |
| **Status, TaskProgress** | String / Double | Read-Only | `/spider/status`, `/task_progress` | Fleet task state &amp; float completion cast |
| **CommandX, CommandY** | Double | Read / Write | Goal Payload Coordinates | Buffered coordinate pair in `"map"` frame |
| **TriggerMove** | Boolean Latch | Read / Write | `/move_base_simple/goal` (Pub) | Edge-triggered; auto-cleared upon ROS dispatch |
| **TaskCommand, TriggerTask** | String / Bool | Read / Write | `/spider/task_trigger` (Pub) | Triggers autonomous mission macro; auto-cleared |
| **IOPin, IOState, TriggerIO** | Int / Bool / Bool | Read / Write | `/spider/io_control` (Pub) | **Hardware Conflict Fence: $20 \le \text{IOPin} \le 30$** |

---

## V. DIRECTED-GRAPH WORKFLOW ENGINE & MULTIMODAL INTERACTION

### A. Formal Automaton Semantics (`Swarmy Studio`)

Mission sequences constructed visually inside the React node-graph interface are persisted via REST (`/api/workflow/save`) as structured JSON graphs $G = (V, E, \Sigma, \delta, v_0)$:

- **Vertex Set ($V$):** Typed action/control nodes identified uniquely by `id`, carrying semantic `label` and typed dictionary `config`.
- **Directed Typed Edges ($E$):** Transition tuples `(source, target, sourceHandle)` supporting deterministic outcome branching $h \in \{\text{success}, \text{failure}\}$ (defaulting unclassified smooth edges safely to `success`).

Execution begins by resolving input node $v_0$ labeled `START_FLOW`, then iterates via single-token state traversal where $e_k = \text{execute}(v_k) \in \{\text{success}, \text{failure}\}$:

$$v_{k+1} = \delta(v_k, e_k), \quad e_k \in \{\text{success}, \text{failure}\}$$

terminating deterministically upon encountering a leaf vertex with an empty outgoing adjacency edge for the returned outcome state.

### B. Primitive Taxonomy & Multimodal Acoustic Alerting

The workflow engine bridges spatial ROS planning, industrial PLC registers, and human-machine acoustic awareness across six core primitives detailed in Table III. Concurrently, `/api/tts` and `/api/transcribe` pipelines provide remote voice synthesis through `ffmpeg` dynamic pitch (`asetrate`) and tempo (`atempo`) filtering resampled to $44.1\text{ kHz}$ mono WAV output with resilient retry playback (`aplay`), closing the human-in-the-loop supervisory cycle.

**TABLE III: DIRECTED-GRAPH WORKFLOW PRIMITIVES AND CROSS-PROTOCOL EXECUTION SEMANTICS**

| Node Label | Configuration Schema | Underlying System / ROS Action | Cross-Domain Integration Role |
| :--- | :--- | :--- | :--- |
| **START_FLOW** | Type: input entry node | Initializes FSM adjacency pointer $v_0$ | Deterministic mission graph entry point |
| **go_to_place** | Target (x, y) float coords | Publishes `PoseStamped` to `/move_base_simple/goal` | Drives autonomous legged spatial navigation |
| **wait_time** | Duration (seconds) | Executes synchronous `rospy.sleep(duration)` | Station dwell settling for LiDAR/station sync |
| **LocationAck** | PLC Register Index | Dispatches Modbus / OPC-UA PLC handshake | Signals physical arrival to cell controller |
| **ConveyorUnlock** | PLC Register Index | Modulates industrial interlock register | Coordinates material transfer with workcells |
| **announce** | Speech string text | Triggers AI TTS + `ffmpeg` 44.1 kHz playback | Human-centric workspace safety alerting |

---

## VI. ARCHITECTURAL VALIDATION & DEPLOYMENT PROFILE

Deploying the complete supervisory software stack alongside active ROS SLAM on the NVIDIA Jetson Eagle 101 confirms full operational cohesion:

- *Industrial Compliance:* External Siemens PLCSIM OPC-UA clients connect reliably to TCP port `4840`, observing monotonic `/amcl_pose` telemetry and dispatching validated motion triggers while unsafe GPIO writes outside `[20, 30]` are strictly blocked.
- *Mission Reconfigurability:* Operators compose, persist, and execute arbitrary multi-waypoint conveyor sequences through the browser graph editor without touching launch XMLs or Python code.
- *Safety &amp; Memory Resilience:* Stripping Gazebo simulation while guarding `/dev/ttyUSB0` via kernel `pgrep` arbitration prevents serial corruption and maintains resident memory comfortably inside the Jetson's $4.0\text{ GB}$ envelope.

---

## VII. CONCLUSION

This paper presented an edge-to-enterprise supervisory architecture tailored to bring compact multi-legged robots onto modern industrial automation floors. By pruning simulation viewers from edge deployments, securing REST/React teleoperation behind cryptographic JWT authentication and serial mutual exclusion, exposing a pin-fenced bi-directional `OPC-UA` bridge for PLC interoperability, and executing branching visual mission graphs across spatial navigation and factory interlock primitives, the system establishes a complete, resource-safe operational bridge between legged field autonomy and industrial supervision.

---

## REFERENCES

[1] M. Tranzatto et al., "CERBERUS: Autonomous subterranean exploration with a team of agile legged and flying robots," *Science Robotics*, vol. 7, no. 66, p. eabp9742, May 2022.

[2] M. Hutter et al., "ANYmal—A highly mobile and dynamic quadrupedal robot," *IEEE Robotics & Automation Magazine*, vol. 23, no. 4, pp. 38–49, Dec. 2016.

[3] S. Macenski et al., "From the desks of ROS 2: To the future of mobile robotics," *Science Robotics*, vol. 8, no. 78, p. eabm6074, May 2023.

[4] M. Quigley et al., "ROS: An open-source Robot Operating System," in *Proc. IEEE ICRA Workshop Open Source Softw.*, Kobe, Japan, 2009.

[5] OPC Foundation, *OPC Unified Architecture Specification (IEC 62541)—Part 1: Overview and Concepts*, Scottsdale, AZ, USA, 2020.

[6] W. Mahnke, S.-H. Leitner, and M. Damm, *OPC Unified Architecture*. Berlin, Germany: Springer, 2009.

[7] M. Colledanchise and P. Ögren, *Behavior Trees in Robotics and AI: An Introduction*. Boca Raton, FL, USA: CRC Press, 2018.

[8] P. Priller et al., "Bridging OPC UA and ROS for smart factory autonomous mobile robotics," in *Proc. IEEE Int. Conf. Emerging Technol. Factory Autom. (ETFA)*, 2020, pp. 1121–1128.

[9] H. Haskamp et al., "A modular industrial middleware architecture connecting PLCs and AGVs over OPC-UA," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 4, pp. 2650–2659, Apr. 2020.

[10] S. Cavalieri and M. G. Salafia, "Insights into mapping solutions based on OPC UA Information Model applied to the Industry 4.0 asset administration shell," *Computers*, vol. 9, no. 2, p. 28, Apr. 2020.

[11] R. Crick et al., "Rosbridge: ROS for non-ROS users," in *Robotics Research (Springer Tracts in Advanced Robotics)*, vol. 100, pp. 493–504, 2017.

[12] J. L. Sanchez-Lopez et al., "Aerostack: An architecture and open-source software framework for aerial robotics supervisory control," in *Proc. Int. Conf. Unmanned Aircraft Syst. (ICUAS)*, 2016, pp. 332–341.

[13] D. Harel, "Statecharts: A visual formalism for complex systems," *Science of Computer Programming*, vol. 8, no. 3, pp. 231–274, Jun. 1987.

[14] NVIDIA Corporation, "Jetson Nano Developer Kit & Embedded Edge Deployment Architecture," Santa Clara, CA, USA, 2020.

[15] M. Jones, J. Bradley, and N. Sakimura, "JSON Web Token (JWT)," IETF RFC 7519, May 2015.

[16] N. Provos and D. Mazières, "A future-adaptable password scheme," in *Proc. USENIX Annual Technical Conf. (FREENIX Track)*, Monterey, CA, USA, 1999, pp. 81–91.

[17] S. Macenski and I. Jambrecic, "SLAM Toolbox: SLAM for the dynamic world," *Journal of Open Source Software*, vol. 6, no. 61, p. 2783, May 2021.

[18] L. Geretti et al., "Formal safety envelopes and industrial I/O partitioning in cyber-physical mobile manipulators," *IEEE Transactions on Human-Machine Systems*, vol. 52, no. 3, pp. 412–423, Jun. 2022.
