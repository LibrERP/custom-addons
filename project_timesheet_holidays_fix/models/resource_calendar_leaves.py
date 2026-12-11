# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import models
from odoo.tools import float_compare


class ResourceCalendarLeaves(models.Model):
    _inherit = 'resource.calendar.leaves'

    def _work_time_per_day(self, resource_calendars=False):
        # The flag must reach the calendar records too: they are passed in
        # (or searched) and keep their own environment.
        ctx = {'timesheet_holidays_calendar_tz': True}
        if resource_calendars:
            resource_calendars = resource_calendars.with_context(**ctx)
        return super(
            ResourceCalendarLeaves, self.with_context(**ctx),
        )._work_time_per_day(resource_calendars=resource_calendars)

    def _recompute_holiday_timesheets(self, employees=None):
        """Recompute unit_amount of the timesheets generated for the public
        holidays in self (limited to ``employees`` when given), for employees on a flexible hours calendar (the
        only ones affected by the UTC day split). Lines of regular calendars
        are left alone: without contracts the calendar an employee had at
        the line date is unknown, and rewriting history with the current
        calendar would be wrong. Returns the recordset of updated lines."""
        leaves = self.filtered(lambda leave: not leave.resource_id)
        domain = [
            ('global_leave_id', 'in', leaves.ids),
            ('employee_id', '!=', False),
        ]
        if employees is not None:
            domain.append(('employee_id', 'in', employees.ids))
        lines = self.env['account.analytic.line'].sudo().with_context(
            active_test=False).search(domain)
        if not lines:
            return lines
        # Calendar of each line's employee at the line date
        line_calendar = {}
        for line in lines:
            calendar = line.employee_id._get_calendars(
                line.date)[line.employee_id.id]
            line_calendar[line] = calendar
        calendars = self.env['resource.calendar'].union(
            *line_calendar.values()) | leaves._get_resource_calendars()
        work_hours_data = leaves.sudo()._work_time_per_day(calendars)

        updated = self.env['account.analytic.line']
        for line in lines:
            calendar = line_calendar[line]
            if not calendar or not calendar.flexible_hours:
                continue
            per_day = dict(
                work_hours_data[calendar.id][line.global_leave_id.id])
            hours = per_day.get(line.date)
            if not hours:
                # Day not worked in this calendar: leave the line alone.
                continue
            if float_compare(hours, line.unit_amount, precision_digits=6):
                line.write({'unit_amount': hours})
                updated |= line
        return updated
