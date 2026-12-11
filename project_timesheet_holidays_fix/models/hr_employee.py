# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import _, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    def _recompute_holiday_timesheets(self):
        """Recompute the public holiday timesheets of the employees in self.
        Returns the recordset of updated lines."""
        leaves = self.env['account.analytic.line'].sudo().with_context(
            active_test=False).search([
                ('global_leave_id', '!=', False),
                ('employee_id', 'in', self.ids),
            ]).global_leave_id
        return leaves._recompute_holiday_timesheets(employees=self)

    def action_recompute_holiday_timesheets(self):
        updated = self._recompute_holiday_timesheets()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success' if updated else 'info',
                'title': _('Holiday timesheets recomputed'),
                'message': _('%(count)s timesheet line(s) updated.',
                             count=len(updated)),
                'sticky': False,
            },
        }
