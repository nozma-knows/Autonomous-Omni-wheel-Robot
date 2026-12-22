"""Exercise the explorer's callbacks without sending Nav2 commands."""

from importlib.util import find_spec
import unittest
from unittest.mock import Mock, patch

from amir_exploration.frontiers import Target

if find_spec('rclpy'):
    from geometry_msgs.msg import Transform
    import rclpy
    from std_srvs.srv import SetBool, Trigger
    from amir_exploration.explorer import Explorer


@unittest.skipUnless(find_spec('rclpy'), 'Requires the ROS 2 Jazzy Python packages')
class MissionFlow(unittest.TestCase):
    def setUp(self):
        rclpy.init(args=[], domain_id=87)
        self.addCleanup(rclpy.try_shutdown)
        with patch('amir_exploration.explorer.ActionClient'):
            self.node = node = Explorer()
        self.addCleanup(node.destroy_node)
        node.now = Mock(return_value=10.0)
        node.active = True
        node.last_map = 10.0
        node.grid = Mock()
        pose = Transform()
        pose.translation.x = 2.5
        pose.rotation.w = 1.0
        node.current_pose = Mock(return_value=pose)
        node.map_pub = Mock()
        self.goals = node.nav.send_goal_async
        self.save = self.enterContext(patch('amir_exploration.explorer.save_map'))
        self.options = self.enterContext(patch('amir_exploration.explorer.viewpoints',
                                               return_value=[]))

    def updates(self, count):
        for _ in range(count):
            self.node.revision += 1
            self.node.last_map = self.node.now()
            self.node.tick()

    def enable(self, value):
        return self.node.set_enabled(SetBool.Request(data=value), SetBool.Response()).success

    def settle(self):
        start = self.node.now()
        for dt in (0, 0.25, 0.5):
            self.node.stop_check.update(start + dt, 0, 0, 0)
        self.node.now.return_value = start + 0.5
        self.node.tick()  # No fresh map yet.
        self.node.map_pub.publish.assert_not_called()
        self.updates(1)

    def test_auto_return_and_retry_failed_save_once(self):
        node = self.node
        self.updates(1)
        node.current_pose.return_value = Transform()
        self.updates(1)
        node.tick()  # Repeated timer tick on the same map.
        self.goals.assert_not_called()
        self.updates(1)
        self.goals.assert_called_once()
        self.assertEqual(self.goals.call_args.args[0].pose.pose.position.x, 2.5)
        node.finish(True, '')
        self.settle()  # Nav2 success away from home is insufficient.
        self.save.assert_not_called()
        node.current_pose.return_value = node.home
        self.save.side_effect = [OSError('disk full'), '/maps/run/map.yaml']
        self.updates(1)
        self.assertIn('map save failed', node.last_status)
        self.assertFalse(node.enabled)
        self.assertTrue(self.enable(True))
        self.settle()
        self.assertEqual(node.phase, 'done')
        self.assertFalse(self.enable(True))
        self.assertFalse(self.enable(False))
        self.updates(3)
        self.assertTrue(node.last_status.startswith('complete: home and stopped'))
        self.goals.assert_called_once()
        node.map_pub.publish.assert_called_once()
        self.assertEqual(self.save.call_count, 2)

    def test_early_return_waits_for_cancel_then_rejected_home_blocks(self):
        node = self.node
        self.options.return_value = [Target(3.0, 1.0, 1, 1, 1)]
        self.updates(1)
        self.assertTrue(node.request_home(Trigger.Request(), Trigger.Response()).success)
        self.updates(2)
        self.goals.assert_called_once()
        handle = Mock(accepted=True)
        node.accepted(Mock(exception=lambda: None, result=lambda: handle))
        handle.cancel_goal_async.assert_called_once()
        node.finish(False, 'canceled')
        node.tick()
        self.assertEqual(self.goals.call_count, 2)
        node.accepted(Mock(exception=lambda: None, result=lambda: Mock(accepted=False)))
        self.assertIn('return home failed', node.last_status)
        self.assertFalse(node.enabled)
        self.assertTrue(self.enable(True))
        node.active = True
        node.tick()
        self.assertEqual(self.goals.call_count, 3)
        self.save.assert_not_called()

    def test_pause_during_return_and_missing_odometry(self):
        node = self.node
        self.updates(3)
        self.assertTrue(self.enable(False))
        self.assertFalse(self.enable(True))
        node.finish(False, 'paused')
        self.updates(2)
        self.goals.assert_called_once()
        self.assertTrue(self.enable(True))
        node.active = True
        node.tick()
        node.finish(True, '')
        node.now.return_value += 16.0
        self.updates(1)
        self.assertFalse(node.enabled)
        self.assertIn('could not confirm', node.last_status)
        self.save.assert_not_called()

    def test_insufficient_clearance_does_not_trigger_return(self):
        self.options.return_value = None
        self.updates(5)
        self.assertFalse(self.node.enabled)
        self.assertIn('blocked', self.node.last_status)
        self.goals.assert_not_called()
        self.save.assert_not_called()

    def test_explore_only(self):
        self.node.finish_mission = False
        self.updates(3)
        self.assertFalse(self.node.enabled)
        self.goals.assert_not_called()
        self.save.assert_not_called()
