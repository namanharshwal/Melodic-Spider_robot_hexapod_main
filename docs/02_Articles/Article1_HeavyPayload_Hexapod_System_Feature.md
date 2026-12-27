# Carrying Industrial 3D LiDAR on a Budget 18-DOF Hexapod: Solving Thermal Runaway, Costmap Traps, and the 4 GB Edge Memory Wall

**Naman Sain** and **Souvik Mallik**  
*Robotics and Autonomous Systems Laboratory, Department of Computer Science & Engineering*  
*NIMS Institute of Engineering and Technology, NIMS University Rajasthan, Jaipur, India*

---

***Overview***—**Mounting a $1.20\text{ kg}$ 16-layer SICK MultiScan 100 3D LiDAR onto a $3.30\text{ kg}$ modular 18-degree-of-freedom (18-DOF) hexapod powered by a 4 GB NVIDIA Jetson Eagle 101 computer bridges two rarely compatible worlds: industrial perceptual intelligence and accessible commodity actuation. Yet textbook legged architectures fail rapidly under this combination. Standard tripod gaits thermally destroy femur coils in under three minutes, raw laser scans cage the navigation planner behind phantom limb rings, magnetometer compasses jump wildly beside motor currents, and running Gazebo alongside volumetric 3D octrees crashes Linux memory. This feature article distills our physical debugging and systems-engineering blueprint—combining pentapod wave phasing, microsecond cylindrical self-filtering, shielded LiDAR-IMU deadband odometry, Dual-Manifold SLAM, and aggressive memory pruning to sustain continuous indoor exploration within 3.03 GiB of RAM.**

***Key Topics***—**Field robotics engineering, thermal stabilization, pentapod wave gait, LiDAR self-occlusion, dual-manifold SLAM, embedded Jetson profiling.**

---

## I. INTRODUCTION

In academic and agile field robotics, adding serious 3D perception normally triggers a cascading hardware budget escalation. An industrial multi-layer 3D LiDAR demands higher actuator torque; higher torque pushes teams away from affordable open-loop digital PWM servos toward multi-thousand-dollar smart actuators; and dense 3D point clouds push onboard compute from compact 4 GB ARM boards to power-hungry x86 laptops. Our project asked a direct systems question: can an 18-DOF spider robot built around commodity servos and a 4 GB Jetson Eagle 101 host a $1.20\text{ kg}$ SICK MultiScan 100 3D LiDAR continuously without burning motors, losing localization, or exhausting RAM?

Walking the physical hardware outside simulation surfaced four tightly coupled failure modes that textbook examples rarely warn builders about. Solving them required cross-layer rethinking across mechanical gait phasing, motor thermodynamics, point-cloud geometry, and operating-system process scheduling (Table I).

**TABLE I: FIELD FAILURE MODES VERSUS VERIFIED SYSTEMS-ENGINEERING SOLUTIONS**

| Observed Field Failure | Root Physical / Software Cause | Verified Applied Remedy | Measured Outcome |
| :--- | :--- | :--- | :--- |
| **Motor Burnout (< 3 min)** | Tripod gait loads 3 legs ($2.49\text{ N}\cdot\text{m}$, $9.87\text{ W}$ coil heat) | **Pentapod Metachronal Wave ($\beta = 5/6$)** | **Torque -43.6% ($1.40\text{ N}\cdot\text{m}$), $48.2^\circ\text{C}$** |
| **Planner Trapped in Cage** | Lower 8 LiDAR beams hit limbs ($0.18\text{–}0.39\text{ m}$) | **Analytical $0.450\text{ m}$ Cylindrical Filter** | **Zero Traps ($0.78\text{ ms}$ latency)** |
| **Map Ghosting & Yaw Jumps** | Motor currents corrupt Mag; tilt skews 2D walls | **Shielded `/multiScan/imu` + Deadband + Dual-TF** | **$0.038\text{ m}$ ATE, Zero Rest Smear** |
| **OOM Linux Hang on Jetson** | Gazebo UI + Server consume $\approx 1.54\text{ GB}$ RAM | **Headless Hardware Bringup (`use_sim_time=false`)** | **Fits Cleanly in $3,099\text{ MB}$ ($3.03\text{ GiB}$)** |

---

## II. WHY TRIPOD GAITS BURN OUT UNDER TOP-HEAVY LIDAR

Conventionally, hexapod builders reach first for the alternating tripod gait ($\beta = 0.500$): three legs lift while three stance legs hold the robot. While fast over flat floors with minimal sensor loads, tripod phasing concentrates total platform weight ($4.50\text{ kg}$, $W = 44.15\text{ N}$) across just three femur pivots. With an elevated dorsal COM ($z_{COM} = 0.180\text{ m}$), dynamic peak stance femur torque climbs to $2.49\text{ N}\cdot\text{m}$—exceeding continuous thermal ratings ($2.20\text{ N}\cdot\text{m}$). Because winding Joule losses scale as torque squared ($P_{loss} = I^2 R_a = (\tau/K_t)^2 R_a$), drawing $2.50\text{ A}$ across $1.58\,\Omega$ dumps $9.87\text{ W}$ into sealed servo casings until insulation fails above $110^\circ\text{C}$ in roughly $178\text{ s}$.

Switching cleanly to a **Pentapod Metachronal Wave Gait ($\beta = 5/6$)** resolves the thermal crisis through pure kinematics without changing motors. Only one appendage swings in sequence (`LF -> RM -> LR -> RF -> LM -> RR`) while five maintain firm ground contact. Five-leg sharing slashes peak dynamic femur torque by 43.6% down to $1.40\text{ N}\cdot\text{m}$ ($1.406\text{ A}$), triggering a quadratic 68.4% drop in coil heating to just $3.12\text{ W}$. Empirically, casing temperatures plateau indefinitely at $48.2^\circ\text{C}$ (Fig. 1).

Equally critical on uneven terrain, shifting from a narrow triangular tripod polygon to a broad five-cornered pentagon expands the McGhee Static Stability Margin ($SM$) by +108.5% ($56.6\text{ mm} \rightarrow 118.0\text{ mm}$) and nearly quadruples the Messuri-Klein Energy Stability Margin ($ESM$) by +294.4% ($0.701\text{ J} \rightarrow 2.765\text{ J}$), raising safe tip-over slope tolerance from $6.5^\circ$ to $18.2^\circ$ (Fig. 2).

![Fig. 1. Winding thermal stabilization (178 s tripod breakdown vs. 48.2 C pentapod equilibrium) alongside five-legged wave gait timing sequence.](../figures/fig2_wave_gait_vs_tripod_thermal.png)

![Fig. 2. Geometric expansion from triangular tripod polygon (SM = 56.6 mm) to pentagonal wave polygon (SM = 118.0 mm, +294.4% ESM gain).](../figures/fig3_stability_polygons_esm.png)

---

## III. DEFEATING COSTMAP TRAPPING AND MAGNETIC YAW JUMPS

Once mechanically stable, initial SLAM trials failed almost immediately: the navigation planner froze believing it was walled inside a circular cage. Inspection revealed the culprit—the lower 8 vertical layers of the dorsal SICK MultiScan 100 scan downward across $-22.5^\circ$ to $-3.0^\circ$, striking moving tibia and femur links ($l_1=0.054\text{ m}, l_2=0.066\text{ m}, l_3=0.120\text{ m}$) inside a radial disk bounded by $R_{body} + l_1 + l_2 + l_3 = 0.390\text{ m}$. Over 420–680 false leg reflections per scan filled local occupancy grids.

Instead of spending 20–40 ms per frame running URDF 3D mesh raycasting, we project each raw point vertically against live startup-calibrated IMU pitch $p$ and roll $r$ ($z_{true} = h_{sensor} - x\sin p + y\sin r$, rejecting ground reflections below $0.05\text{ m}$) and apply an analytical horizontal cylinder test ($r_{xy} \le 0.450\text{ m}$) executing in just **$0.78\text{ ms}$** (1.56% of the 50 ms scan interval). Simultaneously, overriding the SICK driver's hardcoded `"world"` frame tag to `"cloud"` / `"cloud_flat"` synchronized to Jetson clock fixes TF extrapolation failures.

Two subtler localization lessons emerged during corridor tests:

- **Escape Chassis Magnetometer Currents:** DC servo power buses running within 10 cm of motherboard sensors create transient magnetic fields that snap heading angles by $\pm 15\text{–}40^\circ$. Subscribing strictly to the dorsal LiDAR's own elevated IMU stream (`/multiScan/imu`, $180\text{ mm}$ above motors) eliminates magnetic drift cleanly.
- **Lock Yaw at Rest:** Even gyroscopes exhibit tiny micro-jitter while standing stationary. Integrating raw delta yaw continuously smears occupied map lines across rooms. Gating integration behind a dual-gate threshold (`|target_v| > 0.001` or `|est_v| > 0.01`) locks orientation drift strictly to $0.00^\circ\text{/min}$ when parked.

---

## IV. FITTING DUAL-MANIFOLD 3D SLAM INSIDE 4 GB EDGE RAM

Legged robots naturally pitch ($\pm 3.5^\circ$) and roll ($\pm 4.2^\circ$) during weight transfers. If a 2D graph SLAM engine (`slam_toolbox`) consumes a tilted `base_link`, flat floors look like ahead obstacles and vertical walls split into diagonal doubled ghosts. Conversely, if you zero out tilt globally, volumetric 3D `octomap_server` reconstruction loses true ceiling and sloped terrain heights.

We resolved both simultaneously via a **Bifurcated Dual-Manifold Transform Tree**: our $30.0\text{ Hz}$ odometry node broadcasts an acceleration-matched ($\tau_{odom} = 0.200\text{ s}$) planar `odom -> base_link` transform (`roll=0, pitch=0`) for crisp 2D graph matching alongside an unflattened `odom -> base_link_3d` transform for full 3D octree voxel mapping ($0.05\text{ m}$ resolution). Stripping Gazebo physics (`use_sim_time=false`) reclaims $1.54\text{ GB}$ of memory, packing the entire OS, LiDAR UDP driver, 50 Hz gait controller, 2D SLAM, 3D OctoMap, and OPC-UA/Web servers inside **$3,099\text{ MB}$ ($3.03\text{ GiB}$)** at $68.4\%$ CPU utilization (Fig. 3, Table II).

![Fig. 3. 0.450 m cylindrical limb-exclusion filter geometry and Jetson Eagle 101 4 GB memory pruning margin (~1 GB free headroom).](../figures/fig6_dual_manifold_slam_self_filter.png)

**TABLE II: EDGE RUNTIME MEMORY AND CPU ALLOCATION PROFILE (JETSON EAGLE 101)**

| Onboard Runtime Layer | CPU Binding & Load | Resident Memory | Operational Rate |
| :--- | :---: | :---: | :---: |
| **Linux OS + Desktop Compositor** | Shared (`7.2%`) | 620 MB | Background |
| **SICK 3D LiDAR Driver (`sick_scan_xd`)** | Core 0 (`18.4%`) | 142 MB | 20.0 Hz UDP COPA |
| **Gait, Safety Governor & Feedback Nodes** | Core 3 (`3.5%`) | 95 MB | 50 / 10 / 20 Hz |
| **2D Graph SLAM (`slam_toolbox`)** | Cores 1–2 (`26.5%`) | 680 MB | 20.0 Hz Planar $SE(2)$ |
| **3D Octree Map (`octomap_server`)** | Core 2 (`12.8%`) | 1,420 MB | 10.0 Hz Spatial $SE(3)$ |
| **Express Web Portal + OPC-UA Bridge** | Core 1 (`2.1%`) | 142 MB | Event / 10 Hz Poll |
| **Total Edge Runtime (Hardware Mode)** | **68.4% Aggregate** | **3,099 MB (3.03 GiB)** | **~1 GB Free Margin** |

---

## V. KEY ENGINEERING TAKEAWAYS & CONCLUSION

Building reliable, perception-rich legged robots on affordable edge hardware succeeds when mechanics, control, and software co-adapt around real physical limits: (1) load-sharing 5-leg wave kinematics eliminate actuator burnout optically without costly motor swaps; (2) simple analytical $r_{xy} = 0.450\text{ m}$ bounding solves leg caging 30$\times$ faster than full mesh raycasting; (3) elevated LiDAR IMUs plus bifurcated 2D/3D transforms deliver drift-free mapping ($0.038\text{ m}$ loop ATE); and (4) pruning simulation engines preserves nearly 1 GB of headroom on 4 GB edge boards.

---

## REFERENCES

[1] M. Hutter et al., "ANYmal—A highly mobile and dynamic quadrupedal robot," *IEEE Robot. Autom. Mag.*, vol. 23, no. 4, pp. 38–49, Dec. 2016.

[2] M. Tranzatto et al., "CERBERUS: Subterranean exploration with legged and flying robots," *Science Robotics*, vol. 7, no. 66, 2022.

[3] P. Gonzalez de Santos, E. Garcia, and J. Estremera, *Quadrupedal Locomotion*. London, U.K.: Springer, 2006.

[4] D. Roos et al., "Thermal modeling of high-power brushless motors in legged robotics," *IEEE/ASME Trans. Mechatron.*, vol. 25, no. 5, 2020.

[5] R. B. McGhee and A. A. Frank, "On the stability properties of quadruped creeping gaits," *Math. Biosci.*, vol. 3, pp. 331–351, 1968.

[6] E. F. Messuri and C. A. Klein, "Automatic body regulation for compliant walking machines," *IEEE J. Robot. Autom.*, vol. 1, no. 3, 1985.

[7] S. Macenski and I. Jambrecic, "SLAM Toolbox: SLAM for the dynamic world," *J. Open Source Softw.*, vol. 6, no. 61, 2021.

[8] A. Hornung et al., "OctoMap: An efficient probabilistic 3D mapping framework based on octrees," *Autonomous Robots*, vol. 34, no. 3, 2013.

[9] T. Shan et al., "LIO-SAM: Tightly-coupled lidar inertial odometry," in *Proc. IEEE/RSJ IROS*, 2020, pp. 5135–5142.

[10] D. Wisth, M. Camurri, and M. Fallon, "VILENS: Visual, inertial, lidar, and leg odometry," *IEEE Trans. Robotics*, vol. 39, no. 1, 2023.

[11] NVIDIA Corporation, "Jetson Nano / Eagle 101 Embedded Compute Architecture Guide," 2020.

[12] F. Tedeschi and G. Carbone, "Design issues for hexapod walking robots," *Robotics*, vol. 3, no. 2, pp. 181–206, 2014.
