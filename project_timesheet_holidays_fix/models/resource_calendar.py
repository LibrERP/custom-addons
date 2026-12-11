# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from pytz import timezone, utc

from odoo import models


class ResourceCalendar(models.Model):
    _inherit = 'resource.calendar'

    def _attendance_intervals_batch(self, start_dt, end_dt, resources=None,
                                    domain=None, tz=None, lunch=False):
        # project_timesheet_holidays._work_time_per_day forces tz=utc: days
        # are then split on UTC midnight, which double counts (or truncates)
        # holidays starting at local midnight on flexible calendars.
        if (tz is utc and self.tz
                and self.env.context.get('timesheet_holidays_calendar_tz')):
            tz = timezone(self.tz)
        return super()._attendance_intervals_batch(
            start_dt, end_dt, resources=resources, domain=domain, tz=tz,
            lunch=lunch)
