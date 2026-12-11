# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from datetime import datetime

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestHolidayTimesheetHours(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'Flexible 40h Rome',
            'tz': 'Europe/Rome',
            'flexible_hours': True,
            'hours_per_day': 8.0,
            'full_time_required_hours': 40.0,
            'company_id': cls.company.id,
        })
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Flexible Employee',
            'resource_calendar_id': cls.calendar.id,
            'company_id': cls.company.id,
            'tz': 'Europe/Rome',
        })

    def _holiday(self, name, day_from, day_to):
        # Local midnight Europe/Rome (winter) = 23:00 UTC the day before
        return self.env['resource.calendar.leaves'].create({
            'name': name,
            'date_from': datetime(2030, 12, day_from - 1, 23, 0, 0),
            'date_to': datetime(2030, 12, day_to, 22, 59, 59),
            'company_id': self.company.id,
        })

    def _hours(self, leave):
        return leave.timesheet_ids.filtered(
            lambda t: t.employee_id == self.employee).mapped('unit_amount')

    def test_single_holiday_flexible(self):
        """Holiday created alone: was 1h - 1µs instead of 8h."""
        leave = self._holiday('Immacolata', 9, 9)  # Monday
        self.assertEqual(self._hours(leave), [8.0])

    def test_batch_regeneration_flexible(self):
        """Batch regeneration: first holiday was 8h + (1h - 1µs)."""
        leave1 = self._holiday('H1', 9, 9)
        leave2 = self._holiday('H2', 11, 11)
        other = self.env['resource.calendar'].create({
            'name': 'Other flexible', 'tz': 'Europe/Rome',
            'flexible_hours': True, 'hours_per_day': 8.0,
            'full_time_required_hours': 40.0,
        })
        # Calendar change rebuilds future holiday timesheets in one batch
        self.employee.resource_calendar_id = other
        self.assertEqual(self._hours(leave1), [8.0])
        self.assertEqual(self._hours(leave2), [8.0])

    def test_recompute_action(self):
        leave = self._holiday('Immacolata', 9, 9)
        line = leave.timesheet_ids.filtered(
            lambda t: t.employee_id == self.employee)
        line.unit_amount = 8.999999999722222
        updated = self.employee._recompute_holiday_timesheets()
        self.assertEqual(updated, line)
        self.assertEqual(line.unit_amount, 8.0)
        self.assertFalse(self.employee._recompute_holiday_timesheets())
        action = self.employee.action_recompute_holiday_timesheets()
        self.assertEqual(action['tag'], 'display_notification')
