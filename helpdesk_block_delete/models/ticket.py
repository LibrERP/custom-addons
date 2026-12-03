# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

SPAM_RETENTION_DAYS = 7


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    spam = fields.Boolean(
        tracking=True,
        copy=False,
        help="Spam tickets are archived immediately and permanently deleted "
             "%s days after being marked as spam." % SPAM_RETENTION_DAYS,
    )
    spam_date = fields.Datetime(
        string="Marked as Spam On",
        readonly=True,
        copy=False,
    )

    @api.model
    def _spam_vals(self, vals):
        """Keep spam / active / spam_date consistent."""
        vals = dict(vals)
        if "spam" in vals:
            if vals["spam"]:
                vals["active"] = False
                vals["spam_date"] = fields.Datetime.now()
            else:
                vals["spam_date"] = False
                vals.setdefault("active", True)
        elif vals.get("active"):
            # Restoring an archived ticket also removes the spam flag
            vals["spam"] = False
            vals["spam_date"] = False
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([
            self._spam_vals(vals) if vals.get("spam") else vals
            for vals in vals_list
        ])

    def write(self, vals):
        return super().write(self._spam_vals(vals))

    def unlink(self):
        if not (self.env.context.get("helpdesk_spam_purge")
                and all(self.with_context(active_test=False).mapped("spam"))):
            raise UserError(_(
                "Helpdesk tickets cannot be deleted. Archive the ticket instead."
            ))
        return super().unlink()

    @api.model
    def _cron_purge_spam_tickets(self):
        limit_date = fields.Datetime.now() - timedelta(days=SPAM_RETENTION_DAYS)
        tickets = self.with_context(active_test=False).search([
            ("spam", "=", True),
            ("spam_date", "<=", limit_date),
        ])
        tickets.sudo().with_context(helpdesk_spam_purge=True).unlink()
