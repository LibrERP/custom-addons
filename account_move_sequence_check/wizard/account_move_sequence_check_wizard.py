# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import fields, models


class AccountMoveSequenceCheckWizard(models.TransientModel):
    _name = "account.move.sequence.check.wizard"
    _description = "Invoice numbering problems on confirmation"

    move_ids = fields.Many2many("account.move", readonly=True)
    message = fields.Html(readonly=True, sanitize=False)

    def action_confirm_anyway(self):
        self.ensure_one()
        self.move_ids.with_context(sequence_check=False).action_post()
        return {"type": "ir.actions.act_window_close"}
