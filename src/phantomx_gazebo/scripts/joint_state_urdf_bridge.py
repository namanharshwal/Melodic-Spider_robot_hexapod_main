#!/usr/bin/env python
"""
JointState & Gazebo Controller Bridge between legacy phantomx joint names
(j_c1_*, j_thigh_*, j_tibia_*) and hexapod_spider_description REV 3.0 names
(*_coxa_joint, *_femur_joint, *_tibia_joint).

Verified axis signs from URDF kinematics (REP-103):
  - coxa  : +1 (same +Z rotation direction)
  - femur : +1 (same outward pitch-down direction)
  - tibia : -1 (inverted curl direction vs legacy phantomx.urdf)

Modes (private params):
  ~direction: "forward" (legacy -> hexapod), "reverse" (hexapod -> legacy)
  ~input_topic / ~output_topic: JointState topic translation
  ~relay_gazebo_commands (bool): relay /phantomx/<old>_position_controller/command
      -> /hexapod/<new>_controller/command (Float64) and mirror /hexapod/joint_states
      -> /phantomx/joint_states (reverse JointState) for Gazebo compatibility.
"""

from __future__ import print_function
import rospy
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64

# (legacy_name, hexapod_name, sign)
JOINT_MAP = [
    ('j_c1_lf',    'fl_coxa_joint',   1.0),
    ('j_thigh_lf', 'fl_femur_joint',  1.0),
    ('j_tibia_lf', 'fl_tibia_joint', -1.0),
    ('j_c1_lm',    'ml_coxa_joint',   1.0),
    ('j_thigh_lm', 'ml_femur_joint',  1.0),
    ('j_tibia_lm', 'ml_tibia_joint', -1.0),
    ('j_c1_lr',    'rl_coxa_joint',   1.0),
    ('j_thigh_lr', 'rl_femur_joint',  1.0),
    ('j_tibia_lr', 'rl_tibia_joint', -1.0),
    ('j_c1_rf',    'fr_coxa_joint',   1.0),
    ('j_thigh_rf', 'fr_femur_joint',  1.0),
    ('j_tibia_rf', 'fr_tibia_joint', -1.0),
    ('j_c1_rm',    'mr_coxa_joint',   1.0),
    ('j_thigh_rm', 'mr_femur_joint',  1.0),
    ('j_tibia_rm', 'mr_tibia_joint', -1.0),
    ('j_c1_rr',    'rr_coxa_joint',   1.0),
    ('j_thigh_rr', 'rr_femur_joint',  1.0),
    ('j_tibia_rr', 'rr_tibia_joint', -1.0),
]

LEGACY_TO_HEX = {old: (new, sgn) for old, new, sgn in JOINT_MAP}
HEX_TO_LEGACY = {new: (old, sgn) for old, new, sgn in JOINT_MAP}


def translate_joint_state(msg, direction):
    out = JointState()
    out.header = msg.header
    if not out.header.stamp or out.header.stamp.to_sec() == 0.0:
        out.header.stamp = rospy.Time.now()

    table = LEGACY_TO_HEX if direction == 'forward' else HEX_TO_LEGACY
    passthrough = HEX_TO_LEGACY if direction == 'forward' else LEGACY_TO_HEX

    has_vel = len(msg.velocity) == len(msg.name)
    has_eff = len(msg.effort) == len(msg.name)

    for idx, name in enumerate(msg.name):
        pos = msg.position[idx] if idx < len(msg.position) else 0.0
        vel = msg.velocity[idx] if has_vel else 0.0
        eff = msg.effort[idx] if has_eff else 0.0

        if name in table:
            mapped_name, sgn = table[name]
            out.name.append(mapped_name)
            out.position.append(pos * sgn)
            if has_vel:
                out.velocity.append(vel * sgn)
            if has_eff:
                out.effort.append(eff * sgn)
        elif name in passthrough:
            out.name.append(name)
            out.position.append(pos)
            if has_vel:
                out.velocity.append(vel)
            if has_eff:
                out.effort.append(eff)

    return out


class JointStateURDFBridge(object):
    def __init__(self):
        rospy.init_node('joint_state_urdf_bridge', anonymous=False)
        self.relay_gazebo = rospy.get_param('~relay_gazebo_commands', False)

        if self.relay_gazebo:
            self.cmd_pubs = {}
            self.cmd_subs = []
            for old_name, new_name, sgn in JOINT_MAP:
                in_topic = '/phantomx/%s_position_controller/command' % old_name
                out_topic = '/hexapod/%s_controller/command' % new_name
                pub = rospy.Publisher(out_topic, Float64, queue_size=1)
                self.cmd_pubs[new_name] = pub
                self.cmd_subs.append(
                    rospy.Subscriber(
                        in_topic, Float64, self._make_cmd_cb(pub, sgn), queue_size=1
                    )
                )
            self.gz_js_pub = rospy.Publisher('/phantomx/joint_states', JointState, queue_size=10)
            self.gz_js_sub = rospy.Subscriber('/hexapod/joint_states', JointState, self._gz_js_cb, queue_size=10)
            rospy.loginfo("joint_state_urdf_bridge: Gazebo relay mode active (/phantomx <-> /hexapod)")
        else:
            self.direction = rospy.get_param('~direction', 'forward')
            if self.direction not in ('forward', 'reverse'):
                rospy.logerr("Invalid ~direction '%s' (expected 'forward' or 'reverse')", self.direction)
                raise SystemExit(1)
            in_topic = rospy.get_param('~input_topic', '/phantomx/gui_commands')
            out_topic = rospy.get_param('~output_topic', '/hexapod/urdf_joint_states')
            self.pub = rospy.Publisher(out_topic, JointState, queue_size=10)
            self.sub = rospy.Subscriber(in_topic, JointState, self._js_cb, queue_size=10)
            rospy.loginfo(
                "joint_state_urdf_bridge (%s): %s -> %s", self.direction, in_topic, out_topic
            )

    def _make_cmd_cb(self, pub, sgn):
        def _cb(msg):
            pub.publish(Float64(msg.data * sgn))
        return _cb

    def _gz_js_cb(self, msg):
        out = translate_joint_state(msg, 'reverse')
        if out.name:
            self.gz_js_pub.publish(out)

    def _js_cb(self, msg):
        out = translate_joint_state(msg, self.direction)
        if out.name:
            self.pub.publish(out)


if __name__ == '__main__':
    try:
        JointStateURDFBridge()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
