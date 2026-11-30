"""Deliverable 3 ADC tests. Run with python -m unittest -v test_d3_adc.
Expected outcomes follow Part A D2 specifications, D3 safety requirements and interface contract §7.
No live Monitoring System is required.
"""
import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from types import SimpleNamespace
from adc_app import ADCApplication
from models import Mode, Severity
import test_monitor_link


class ADCPlanTests(unittest.TestCase):
    def setUp(self):
        self.app = ADCApplication()
        self.nurse = self.app.auth.login('nurse1', 'Nurse123!!!')
        self.app.current_user = self.nurse
        self.pharm = self.app.store.get_user('pharm1')
        self.admin = self.app.store.get_user('admin1')
        self.med = self.app.store.get_medication('MED-001')
        self.d = self.app.dispensing
        self.unlock = patch.object(self.app.hardware, 'unlock', wraps=self.app.hardware.unlock).start()
        self.addCleanup(patch.stopall)

    def start(self, quantity=1, request='D3-REQ', user=None):
        return self.d.start_dispense(self.nurse if user is None else user, 'MED-001', quantity, request)

    def test_T_ADC_01_correct_container(self):
        self.assertEqual('Container 1', self.start())
        self.unlock.assert_called_once_with('Container 1')
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_02_duplicate_container(self):
        with self.assertRaises(ValueError):
            self.app.inventory.add_medication(self.pharm, 'Test', '1mg', 'P', 1, 'Container 1')
        self.assertEqual(2, len(self.app.store.medications))
        self.unlock.assert_not_called()

    def test_T_ADC_03_no_user(self):
        with self.assertRaises(PermissionError):
            self.d.start_dispense(None, 'MED-001', 1, 'D3-REQ')
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_04_zero_stock(self):
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 0)
        with self.assertRaises(ValueError):
            self.start()
        self.unlock.assert_not_called()
        self.assertEqual(0, self.med.quantity)

    def test_T_ADC_05_stock_boundary(self):
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 1)
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        self.assertEqual(0, self.d.complete_dispense(self.nurse, 1))

    def test_T_ADC_06_over_stock(self):
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 1)
        with self.assertRaises(ValueError):
            self.start(2)
        self.unlock.assert_not_called()
        self.assertEqual(1, self.med.quantity)

    def test_T_ADC_07_permission(self):
        self.nurse.medication_permissions['MED-001'] = 1
        with self.assertRaises(PermissionError):
            self.start(2)
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_08_policy_limit(self):
        self.app.store.policies[self.med.policy_group].max_quantity = 1
        with self.assertRaises(PermissionError):
            self.start(2)
        self.unlock.assert_not_called()
        self.assertEqual('DISPENSE_REJECTED', self.app.logger.events()[-1].event_type)

    def test_T_ADC_09_pending_closed(self):
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        self.unlock.reset_mock()
        self.assertFalse(self.app.hardware.is_open())
        with self.assertRaises(PermissionError):
            self.start(request='D3-SECOND')
        self.unlock.assert_not_called()

    def test_T_ADC_10_open_no_pending(self):
        self.app.hardware.open_location = 'Container 2'
        self.assertIsNone(self.d.pending_dispense())
        with self.assertRaises(PermissionError):
            self.start()
        self.unlock.assert_not_called()

    def test_T_ADC_11_confirm_before_close(self):
        self.start(2)
        with self.assertRaises(PermissionError):
            self.d.complete_dispense(self.nurse, 1)
        self.assertEqual(10, self.med.quantity)
        self.d.close_dispense_drawer(self.nurse)
        self.assertEqual(9, self.d.complete_dispense(self.nurse, 1))

    def test_T_ADC_12_confirmation_above_request(self):
        self.start(2)
        self.d.close_dispense_drawer(self.nurse)
        with self.assertRaises(ValueError):
            self.d.complete_dispense(self.nurse, 3)
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_13_cancel(self):
        self.start()
        self.d.cancel_dispense(self.nurse)
        self.assertFalse(self.med.available)
        self.assertEqual(10, self.med.quantity)
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 9)
        self.assertTrue(self.med.available)
        self.assertEqual(9, self.med.quantity)

    def test_T_ADC_14_failed_close(self):
        self.start()
        self.app.hardware.fail_close = True
        with self.assertRaises(RuntimeError):
            self.d.close_dispense_drawer(self.nurse)
        self.assertFalse(self.med.available)
        self.assertEqual(10, self.med.quantity)
        self.assertEqual(Mode.FAULT, self.app.faults.mode)

    def test_T_ADC_15_error_clear(self):
        t = time.monotonic()
        f = self.app.faults.raise_fault(Severity.ERROR, 'DRAWER', 'Test')
        self.assertEqual(Mode.FAULT, self.app.faults.mode)
        self.assertLessEqual(time.monotonic()-t, 3)
        with self.assertRaises(PermissionError):
            self.start()
        self.unlock.assert_not_called()
        with self.assertRaises(PermissionError):
            self.app.faults.clear_fault(f.fault_id, self.pharm)
        self.app.faults.resolve_condition(f.fault_id)
        self.app.faults.clear_fault(f.fault_id, self.pharm)
        self.assertEqual(Mode.NORMAL, self.app.faults.mode)

    def test_T_ADC_16_critical_clear(self):
        f = self.app.faults.raise_fault(Severity.CRITICAL, 'SOFTWARE', 'Test')
        self.assertEqual(Mode.FAULT, self.app.faults.mode)
        self.app.faults.resolve_condition(f.fault_id)
        with self.assertRaises(PermissionError):
            self.app.faults.clear_fault(f.fault_id, self.pharm)
        self.app.faults.clear_fault(f.fault_id, self.admin)
        self.assertEqual(Mode.NORMAL, self.app.faults.mode)

    def test_T_ADC_17_duplicate_request(self):
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        self.d.complete_dispense(self.nurse, 1)
        self.unlock.reset_mock()
        with self.assertRaises(ValueError):
            self.start()
        self.unlock.assert_not_called()
        self.assertEqual(9, self.med.quantity)

    def test_T_ADC_18_rejection_audited(self):
        # SR-ADC-02 explicitly requires recording rejected requests.
        self.nurse.medication_permissions['MED-001'] = 1
        before = len(self.app.logger.events())
        with self.assertRaises(PermissionError):
            self.start(2)
        self.unlock.assert_not_called()
        self.assertGreater(len(self.app.logger.events()), before, 'Permission rejection was not audited')

    def test_T_ADC_19_stale_session(self):
        # Direct controller call after session expiry: test the SR at the unlock boundary.
        # The normal GUI path is separately exercised by test_gui_integration.py.
        self.app.last_activity = datetime.now().astimezone() - timedelta(seconds=76)
        self.app._touch()
        self.assertIsNone(self.app.current_user)
        with self.assertRaises(PermissionError):
            self.start()
        self.unlock.assert_not_called()


    def test_T_ADC_30_replenish_at_capacity(self):
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 19)
        self.assertEqual(20, self.app.inventory.replenish(self.pharm, 'MED-001', 1))
        event = self.app.logger.events()[-1]
        self.assertEqual('REPLENISHMENT', event.event_type)
        self.assertEqual(20, event.details['new'])

    def test_T_ADC_31_replenish_over_capacity(self):
        self.app.inventory.correct_quantity(self.pharm, 'MED-001', 19)
        with self.assertRaises(ValueError):
            self.app.inventory.replenish(self.pharm, 'MED-001', 2)
        self.assertEqual(19, self.med.quantity)

    def test_T_ADC_32_unknown_medication(self):
        with self.assertRaises(ValueError):
            self.d.start_dispense(self.nurse, 'UNKNOWN', 1, 'D3-REQ')
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_33_unlock_failure(self):
        self.app.hardware.fail_unlock = True
        with self.assertRaises(RuntimeError):
            self.start()
        self.assertEqual(Mode.FAULT, self.app.faults.mode)
        self.assertEqual(10, self.med.quantity)
        self.assertNotIn('D3-REQ', self.app.store.completed_requests)
        self.assertFalse(self.app.hardware.is_open())

    def test_T_ADC_34_repeat_confirmation(self):
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        self.d.complete_dispense(self.nurse, 1)
        self.unlock.reset_mock()
        with self.assertRaises(PermissionError):
            self.start(request='D3-SECOND')
        self.unlock.assert_not_called()
        self.assertEqual(9, self.med.quantity)
        self.assertEqual('Container 1', self.d.start_dispense(
            self.nurse, 'MED-001', 1, 'D3-SECOND', repeat_confirmed=True))
        self.unlock.assert_called_once_with('Container 1')

    def test_T_ADC_35_warning_not_blocking(self):
        self.app.faults.raise_fault(Severity.WARNING, 'TEST_WARNING', 'Test', False)
        self.assertEqual(Mode.NORMAL, self.app.faults.mode)
        self.assertEqual('Container 1', self.start())

    def test_T_ADC_36_non_integer_quantity(self):
        # Defensive API input outside specified integer domain.
        with self.assertRaises(ValueError):
            self.start(1.5)
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_37_zero_requested_quantity(self):
        with self.assertRaises(ValueError):
            self.start(0)
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_38_above_stock_same_fixture(self):
        with self.assertRaises(ValueError):
            self.start(11)
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_39_unavailable_stock(self):
        self.app.inventory.mark_unavailable(self.pharm, 'MED-001')
        with self.assertRaises(ValueError):
            self.start()
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_40_maintenance_blocks_dispense(self):
        self.app.faults.enter_maintenance(self.admin)
        with self.assertRaises(PermissionError):
            self.start()
        self.unlock.assert_not_called()
        self.assertEqual(10, self.med.quantity)

    def test_T_ADC_41_zero_confirmed_quantity(self):
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        self.assertEqual(10, self.d.complete_dispense(self.nurse, 0))
        event = self.app.logger.events()[-1]
        self.assertEqual('DISPENSE_COMPLETED', event.event_type)
        self.assertEqual(0, event.details['confirmed_quantity'])

    def test_T_ADC_42_negative_confirmed_quantity(self):
        self.start()
        self.d.close_dispense_drawer(self.nurse)
        with self.assertRaises(ValueError):
            self.d.complete_dispense(self.nurse, -1)
        self.assertEqual(10, self.med.quantity)
        self.assertNotIn('D3-REQ', self.app.store.completed_requests)


class ADCContractTests(unittest.TestCase):
    # Reuse the existing real localhost HTTP fake and setup without inheriting its tests.
    setUp = test_monitor_link.MonitorLinkTest.setUp
    tearDown = test_monitor_link.MonitorLinkTest.tearDown
    new_link = test_monitor_link.MonitorLinkTest.new_link
    transactions_of_last_heartbeat = test_monitor_link.MonitorLinkTest.transactions_of_last_heartbeat

    def test_T_ADC_23_timeout_retains_transaction(self):
        from monitor_link import REQUEST_TIMEOUT_SECONDS, HEARTBEAT_PERIOD_SECONDS
        self.assertEqual(10, REQUEST_TIMEOUT_SECONDS)
        self.assertEqual(30, HEARTBEAT_PERIOD_SECONDS)
        self.link.cycle()
        self.app.dispensing.dispense(self.nurse, 'MED-001', 1, 'D3-REQ', 1)
        before = len(self.monitoring.heartbeats())
        self.monitoring.next_delay = [0.3]
        # Exercise the actual HTTP timeout path without a ten-second wall-clock wait.
        with patch('monitor_link.REQUEST_TIMEOUT_SECONDS', 0.1):
            self.link.cycle()
        self.assertEqual(before + 1, len(self.monitoring.heartbeats()))
        self.assertIsNotNone(self.link.last_error)
        self.assertFalse(self.app.logger.events()[-1].acknowledged)
        first = self.transactions_of_last_heartbeat()
        self.link.cycle()  # driver advances to the next heartbeat cycle
        self.assertEqual(first, self.transactions_of_last_heartbeat())
        self.assertIsNone(self.link.last_error)
        self.assertTrue(self.app.logger.events()[-1].acknowledged)

    def test_T_ADC_24_warning_transmitted(self):
        self.app.logger.EVENT_CAPACITY = 20
        for i in range(18):
            self.app.logger.record('FILL')
        self.link.cycle()
        [alarm] = self.transactions_of_last_heartbeat()
        self.assertEqual(('alarm', 'hardware_fault', 'warning'),
                         (alarm['type'], alarm['alarmType'], alarm['severity']))
        self.assertEqual(Mode.NORMAL, self.app.faults.mode)


    def _drive_scheduler(self, end, on_wait=None, cycle_duration=0):
        """Drive actual _run loop with virtual monotonic time and real local HTTP."""
        clock = SimpleNamespace(now=0)
        calls = []
        real_cycle = self.link.cycle
        def cycle():
            calls.append(clock.now)
            real_cycle()
            clock.now += cycle_duration
        def wait(seconds):
            clock.now += seconds
            if on_wait:
                on_wait(clock.now)
        stop = SimpleNamespace(is_set=lambda: clock.now > end, wait=wait)
        with patch('monitor_link.time', SimpleNamespace(monotonic=lambda: clock.now)), patch.object(self.link, '_stop', stop), patch.object(self.link, 'cycle', side_effect=cycle):
            self.link._run()
        return calls

    def test_T_ADC_43_retry_at_heartbeat_rhythm(self):
        self.app.dispensing.dispense(self.nurse, 'MED-001', 1, 'SCHED-REQ', 1)
        self.monitoring.next_status = [200, 503, 200]
        self.assertEqual([0, 30], self._drive_scheduler(30))
        first, second = self.monitoring.heartbeats()
        self.assertEqual(first['transactions'], second['transactions'])
        self.assertEqual(1, len(first['transactions']))
        self.assertTrue(self.app.logger.events()[-1].acknowledged)

    def test_T_ADC_44_alarm_breaks_retry_wait(self):
        self.monitoring.next_status = [200, 503, 200, 200]
        def new_alarm(t):
            if t == 5:
                self.app.faults.raise_fault(Severity.WARNING, 'TEST_ALARM', 'New alarm', False)
        self.assertEqual([0, 5, 35], self._drive_scheduler(35, new_alarm))
        heartbeats = self.monitoring.heartbeats()
        self.assertEqual([], heartbeats[0]['transactions'])
        self.assertEqual('alarm', heartbeats[1]['transactions'][0]['type'])
        self.assertEqual([], heartbeats[2]['transactions'])

    def test_T_ADC_45_serial_scheduler_waits_for_response(self):
        # Model 10 s inside each synchronous cycle; the worker waits until return.
        self.assertEqual([0, 40, 80], self._drive_scheduler(80, cycle_duration=10))
        self.assertEqual(3, len(self.monitoring.heartbeats()))

    def test_T_ADC_46_restart_retains_unacknowledged_transaction(self):
        self.app.dispensing.dispense(self.nurse, 'MED-001', 1, 'RESTART-REQ', 1)
        self.monitoring.next_status = [200, 503]
        self.link.cycle()
        before = self.monitoring.heartbeats()[-1]
        self.assertEqual(1, len(before['transactions']))
        # Rebuild application AND link, retaining only the identity file.
        self.app = ADCApplication()
        self.link = self.new_link()
        self.link.cycle()
        after = self.monitoring.heartbeats()[-1]
        self.assertEqual(before['adcId'], after['adcId'])
        self.assertEqual(before['transactions'], after['transactions'],
                         'Unacknowledged transaction lost across application restart')


class ADCWarningDisplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_gui_integration import DesktopWorkflowTests
        DesktopWorkflowTests.setUpClass()

    def setUp(self):
        from test_gui_integration import DesktopWorkflowTests
        DesktopWorkflowTests.setUp(self)

    def tearDown(self):
        from test_gui_integration import DesktopWorkflowTests
        DesktopWorkflowTests.tearDown(self)

    def test_T_ADC_47_audit_warning_visible(self):
        from tkinter import ttk
        from test_gui_integration import DesktopWorkflowTests, descendants
        DesktopWorkflowTests.login(self, 'nurse1', 'Nurse123!!!')
        logger = self.gui.app.logger
        logger.EVENT_CAPACITY = 20
        while len(logger.events()) < 18:
            logger.record('FILL')
        self.gui._navigate('Faults')
        self.root.update_idletasks()
        rows = [tree.item(row, 'values') for tree in descendants(self.root)
                if isinstance(tree, ttk.Treeview) for row in tree.get_children()]
        warnings = [r for r in rows if 'AUDIT_LOG_NEARLY_FULL' in r]
        self.assertEqual(1, len(warnings))
        self.assertIn('WARNING', warnings[0])
        self.assertTrue(any('archive it before it blocks' in v for v in warnings[0]))
        self.assertEqual(Mode.NORMAL, self.gui.app.faults.mode)


if __name__ == '__main__':
    unittest.main(verbosity=2)
