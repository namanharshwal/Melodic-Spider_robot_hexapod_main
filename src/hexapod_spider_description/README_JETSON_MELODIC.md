# hexapod_spider_description — ROS Melodic (Ubuntu 18.04 / Jetson Nano)

**Ethical Robotics | Designer & Developer : NAMAN HARSHWAL**

Complete 18-DOF Hexapod Spider Robot URDF description package (**REV 3.0**) exported from SolidWorks 2024 with verified zero-collision leg kinematics, exact stealth CAD colors matching the assembly, front-face 2-tone gold nameplate, 112 stainless M3 fasteners, 6 hollow OD Ø65 / ID Ø60 mm black rubber ball foot shoes, and realistic hardware mass/inertia parameters.

## 1. Copy to Jetson Nano & Build
```bash
scp -r hexapod_spider_description jetson@<JETSON_IP>:~/catkin_ws/src/
ssh jetson@<JETSON_IP>
cd ~/catkin_ws
rosdep install --from-paths src --ignore-src -r -y
catkin_make
source devel/setup.bash
```

## 2. Verify URDF & Kinematic Tree (Ubuntu 18.04 / Melodic)
```bash
sudo apt-get install -y liburdfdom-tools ros-melodic-joint-state-publisher-gui
check_urdf ~/catkin_ws/src/hexapod_spider_description/urdf/hexapod_spider_description.urdf
urdf_to_graphiz ~/catkin_ws/src/hexapod_spider_description/urdf/hexapod_spider_description.urdf
```

## 3. Visualize in RViz (with interactive 18-joint sliders)
```bash
roslaunch hexapod_spider_description display.launch
```

## 4. Launch on Real Hardware (Jetson Nano)
Publish your 18 servo angles (in radians) on `/joint_states` using the exact joint names in `config/joint_names_hexapod_spider_description.yaml`, then:
```bash
roslaunch hexapod_spider_description real_hardware_state_publisher.launch
```
On your workstation (same `ROS_MASTER_URI`):
```bash
rosrun rviz rviz -d $(rospack find hexapod_spider_description)/rviz/hexapod.rviz
```

## 5. Gazebo 9 Simulation (Melodic)
```bash
roslaunch hexapod_spider_description gazebo.launch
```
Ball shoe rubber contact parameters in `hexapod_spider_description.xacro`: `mu1=mu2=1.8`, `kp=250000`, `kd=15`, analytic sphere collision `r=0.0325 m`.

## 6. Coordinate Convention & Joint Sign Table (REP-103: X Forward, Y Left, Z Up)
- **Zero pose (all joints = `0 rad`)**: all 6 legs extended radially flat (`±45°, ±90°, ±135°`).
- **Coxa joints (`*_coxa_joint`)**: `axis = [0, 0, 1]` (+Z up, CCW from top), limits **`±20° (±0.3491 rad)`** — zero leg-to-leg collision even in worst-case scissor pose!
- **Femur joints (`*_femur_joint`)**: `axis = [0, 1, 0]` (+Y left; **positive pitches leg DOWN** toward floor), CAD limits **`±75° (±1.3090 rad)`** *(tip: use `[-65°, +75°]` in software if keeping protruding M3×12 SHCS heads on the servo horns)*.
- **Tibia joints (`*_tibia_joint`)**: `axis = [0, 1, 0]` (+Y left; **positive curls tibia DOWN** toward floor), limits **`±85° (±1.4835 rad)`**.
- **Recommended standing pose**: `coxa = 0°`, `femur = +25° (+0.436 rad)`, `tibia = +65° (+1.134 rad)` → tibia vertical, chassis height **`188.9 mm`** above `Z = 0` ground.
- **RDS3115 MG torque/speed**: `effort = 1.471 N·m` (15 kg·cm), `velocity = 6.28 rad/s`.

## 7. Exact Hardware Servo Mapping
| Leg | Neutral Angle | Coxa Servo | Femur Servo | Tibia Servo |
|---|---|---|---|---|
| `fl` (Front-Left)   | `+45°`  | `RDS3115 MG-12` | `RDS3115 MG-19` | `RDS3115 MG-26` |
| `ml` (Middle-Left)  | `+90°`  | `RDS3115 MG-10` | `RDS3115 MG-16` | `RDS3115 MG-22` |
| `rl` (Rear-Left)    | `+135°` | `RDS3115 MG-11` | `RDS3115 MG-20` | `RDS3115 MG-27` |
| `fr` (Front-Right)  | `-45°`  | `RDS3115 MG-13` | `RDS3115 MG-17` | `RDS3115 MG-24` |
| `mr` (Middle-Right) | `-90°`  | `RDS3115 MG-6`  | `RDS3115 MG-15` | `RDS3115 MG-21` |
| `rr` (Rear-Right)   | `-135°` | `RDS3115 MG-14` | `RDS3115 MG-18` | `RDS3115 MG-25` |

## 8. Key Specifications (REV 3.0)
- **URDF Structure**: `34` links | `33` joints (`18` revolute, `15` fixed) | `48` visual sub-meshes | `16` unique CAD colors
- **Total Realistic Mass**: **`3.222 kg`** (`3.221743 kg`, incl. 6× `27.6 g` hollow ball shoes, `6.5 g` nameplate, 112× `0.75 g` M3 fasteners)
- **Coxa / Femur / Tibia Lengths**: **`34.00 mm / 89.40 mm / 116.58 mm`** (to ball center; **`149.08 mm`** outer ball contact)
- **Ball Foot Shoes (6×)**: **OD `Ø65.00 mm`, ID `Ø60.00 mm` (`R30.00 mm` inner), wall `2.50 mm`, matte black rubber**, tapered slip-fit cut slot (`60.80 mm` wide, `±14.8 → ±6.2 mm` height)
- **Nameplate (Front Chest Face)**: **`50.0 × 24.0 × 2.8 mm`**, obsidian base + 3D brushed gold text at `base_link` **`xyz = [0.12105, 0.00000, 0.05535] m`** (`det = +1`, upright & front-facing)
- **Fasteners (112×)**: `56×` ISO 4762 M3×12 SHCS + `56×` ISO 4032 M3 hex nuts (`base_link`: 16 pcs, each `*_coxa_link`: 8 pcs, each `*_tibia_link`: 8 pcs)
- **Front/Rear / Middle Coxa Mounts**: **`X = ±120.50 mm, Y = ±59.50 mm`** / **`X = 0.00 mm, Y = ±101.00 mm`**
- **LiDAR Optical Frame (`lidar_link`)**: **`xyz = [0.0000, 0.0000, 0.1888] m`** from `base_link`
