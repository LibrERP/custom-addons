# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import _, fields, models
from odoo.exceptions import AccessError

NEXT_NUMBER_HELP = (
    "Number the next entry of the current period will get. Changing it "
    "changes the sequence, so it applies to every journal using the same "
    "sequence."
)


class AccountJournal(models.Model):
    _inherit = "account.journal"

    sequence_number_next = fields.Integer(
        string="Next number",
        compute="_compute_sequence_number_next",
        inverse="_inverse_sequence_number_next",
        help=NEXT_NUMBER_HELP,
    )
    refund_sequence_number_next = fields.Integer(
        string="Credit note next number",
        compute="_compute_sequence_number_next",
        inverse="_inverse_refund_sequence_number_next",
        help=NEXT_NUMBER_HELP,
    )

    def _sequence_check_number_next(self, sequence):
        """Next number of the sequence for today, without creating
        the period (next_by_id would create it starting from 1)."""
        number_next = 0
        if sequence:
            sequence = sequence.sudo()
            current = sequence
            if sequence.use_date_range:
                today = fields.Date.context_today(self)
                current = self.env["ir.sequence.date_range"].sudo().search(
                    [
                        ("sequence_id", "=", sequence.id),
                        ("date_from", "<=", today),
                        ("date_to", ">=", today),
                    ],
                    limit=1,
                )
            number_next = current.number_next_actual if current else 1
        return number_next

    def _sequence_check_set_number_next(self, sequence, number_next):
        if sequence:
            if not self.env.user.has_group("account.group_account_manager"):
                raise AccessError(
                    _("Only accounting managers can change the next number.")
                )
            today = fields.Date.context_today(self)
            current = sequence.sudo()._get_current_sequence(today)
            current.number_next_actual = number_next

    def _compute_sequence_number_next(self):
        for journal in self:
            journal.sequence_number_next = journal._sequence_check_number_next(
                journal.sequence_id
            )
            journal.refund_sequence_number_next = (
                journal._sequence_check_number_next(journal.refund_sequence_id)
            )

    def _inverse_sequence_number_next(self):
        for journal in self:
            journal._sequence_check_set_number_next(
                journal.sequence_id, journal.sequence_number_next
            )

    def _inverse_refund_sequence_number_next(self):
        for journal in self:
            journal._sequence_check_set_number_next(
                journal.refund_sequence_id, journal.refund_sequence_number_next
            )
