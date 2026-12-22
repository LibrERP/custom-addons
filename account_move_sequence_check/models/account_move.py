# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

import re
from collections import defaultdict

from markupsafe import Markup, escape

from odoo import _, fields, models

# Max number of out-of-order pairs listed per sequence, to keep the alert readable
MAX_ORDER_PROBLEMS = 10


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        """The invoice form 'Confirm' button sets `sequence_check` in the context:
        in that case, before posting, look for holes / out-of-order dates in the
        numbering and, if any, let the user decide in a dialog."""
        if self.env.context.get("sequence_check"):
            # Drop the flag so nothing called from here gets intercepted again
            moves = self.with_context(sequence_check=False)
            problems = moves._sequence_check_posting_problems()
            if problems:
                return moves._sequence_check_wizard_action(problems)
            return super(AccountMove, moves).action_post()
        return super().action_post()

    def _sequence_check_wizard_action(self, problems):
        wizard = self.env["account.move.sequence.check.wizard"].create(
            {
                "move_ids": [fields.Command.set(self.ids)],
                "message": self._sequence_check_format(problems),
            }
        )
        return {
            "name": _("Invoice numbering problems"),
            "type": "ir.actions.act_window",
            "res_model": wizard._name,
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
            "context": {"sequence_check": False},
        }

    # ------------------------------------------------------------------
    # Sequence helpers
    # ------------------------------------------------------------------

    def _sequence_check_get_sequence(self):
        """Same choice made by account_move_name_sequence when numbering."""
        self.ensure_one()
        journal = self.journal_id
        if (
            self.move_type in ("out_refund", "in_refund")
            and journal.type in ("sale", "purchase")
            and journal.refund_sequence
            and journal.refund_sequence_id
        ):
            return journal.refund_sequence_id
        return journal.sequence_id

    def _sequence_check_accounting_date(self):
        """Accounting date the move has, or will have once posted:
        _post() sets an empty sale invoice date to today, and date follows it."""
        self.ensure_one()
        if self.is_sale_document(include_receipts=True) and not self.invoice_date:
            return fields.Date.context_today(self)
        return self.date

    def _sequence_check_date(self):
        """Date that must grow with the number: the document date for sales,
        the registration date for purchases (supplier dates are not ordered)."""
        self.ensure_one()
        if self.is_sale_document(include_receipts=True):
            return self.invoice_date or self._sequence_check_accounting_date()
        return self.date

    def _sequence_check_key(self):
        """Identify the numbering 'register' the move belongs to:
        (sequence, date range, prefix, suffix), or False if not applicable.
        The date range is False when the sequence does not use date ranges."""
        self.ensure_one()
        sequence = self._sequence_check_get_sequence()
        date = self._sequence_check_accounting_date()
        if sequence and self.is_invoice(include_receipts=True) and date:
            date_range = self.env["ir.sequence.date_range"]
            range_date = date
            if sequence.use_date_range:
                date_range = date_range.search(
                    [
                        ("sequence_id", "=", sequence.id),
                        ("date_from", "<=", date),
                        ("date_to", ">=", date),
                    ],
                    limit=1,
                )
                # No range yet: next_by_id would create a yearly one
                range_date = date_range.date_from or date.replace(month=1, day=1)
            prefix, suffix = sequence.with_context(
                ir_sequence_date=date,
                ir_sequence_date_range=range_date,
            )._get_prefix_suffix()
            if self._sequence_check_in_register(prefix, suffix):
                return sequence, date_range, prefix, suffix
        return False

    def _sequence_check_in_register(self, prefix, suffix):
        """A move keeps its number when (re)posted: if it already has one, it
        belongs to the register its number fits. A number from another
        register (e.g. NAC/2026/0001 in a journal now numbering 2026/...,
        or an old prefix) is not this register's business."""
        self.ensure_one()
        if self.name and self.name != "/":
            number_re = self._sequence_check_regex(prefix, suffix)
            return bool(number_re.match(self.name))
        return True

    @staticmethod
    def _sequence_check_regex(prefix, suffix):
        return re.compile("^%s(\\d+)%s$" % (re.escape(prefix), re.escape(suffix)))

    def _sequence_check_problems(self, key, new_numbers=None):
        """Return a list of problem descriptions (plain strings) for a register.

        :param key: as returned by _sequence_check_key()
        :param new_numbers: {number: date} of numbers about to be assigned
        """
        sequence, date_range, prefix, suffix = key
        new_numbers = new_numbers or {}
        number_re = self._sequence_check_regex(prefix, suffix)
        journals = self.env["account.journal"].search(
            [
                "|",
                ("sequence_id", "=", sequence.id),
                ("refund_sequence_id", "=", sequence.id),
            ]
        )
        domain = [
            ("journal_id", "in", journals.ids),
            ("name", "=like", "%s%%%s" % (prefix, suffix)),
        ]
        if date_range:
            domain += [
                ("date", ">=", date_range.date_from),
                ("date", "<=", date_range.date_to),
            ]
        moves = self.env["account.move"].search(domain)

        by_number = defaultdict(list)
        dates = {}
        for move in moves:
            match = number_re.match(move.name)
            if match:
                number = int(match.group(1))
                by_number[number].append(move)
                dates[number] = move._sequence_check_date()

        problems = []
        for number in sorted(by_number):
            used_by = by_number[number]
            if len(used_by) > 1:
                problems.append(
                    _("Number %(name)s is used %(count)s times (%(journals)s).")
                    % {
                        "name": used_by[0].name,
                        "count": len(used_by),
                        "journals": ", ".join(
                            move.journal_id.code for move in used_by
                        ),
                    }
                )
        for number in sorted(set(new_numbers) & set(by_number)):
            problems.append(
                _(
                    "The invoice would get number %(name)s, already used in "
                    "journal %(journals)s."
                )
                % {
                    "name": by_number[number][0].name,
                    "journals": ", ".join(
                        move.journal_id.code for move in by_number[number]
                    ),
                }
            )
        dates.update(new_numbers)
        problems += self._sequence_check_holes(
            sequence, date_range, prefix, suffix, set(by_number) | set(new_numbers)
        )
        problems += self._sequence_check_order(sequence, prefix, suffix, dates)
        return problems

    def _sequence_check_name(self, sequence, prefix, suffix, number):
        return "%s%0*d%s" % (prefix, sequence.padding, number, suffix)

    def _sequence_check_holes(self, sequence, date_range, prefix, suffix, numbers):
        problems = []
        if numbers:
            # Numbers up to number_next - 1 have been handed out, so a deleted
            # last invoice is a hole too
            next_number = (date_range or sequence).number_next_actual
            last = max(max(numbers), next_number - 1)
            missing = sorted(set(range(min(numbers), last + 1)) - numbers)
            for first, end in self._sequence_check_ranges(missing):
                if first == end:
                    problems.append(
                        _("Number %s is missing.")
                        % self._sequence_check_name(sequence, prefix, suffix, first)
                    )
                else:
                    problems.append(
                        _("Numbers from %(first)s to %(last)s are missing.")
                        % {
                            "first": self._sequence_check_name(
                                sequence, prefix, suffix, first
                            ),
                            "last": self._sequence_check_name(
                                sequence, prefix, suffix, end
                            ),
                        }
                    )
        return problems

    @staticmethod
    def _sequence_check_ranges(numbers):
        """[1, 2, 3, 7, 9, 10] -> [(1, 3), (7, 7), (9, 10)]"""
        ranges = []
        for number in numbers:
            if ranges and ranges[-1][1] == number - 1:
                ranges[-1][1] = number
            else:
                ranges.append([number, number])
        return [tuple(r) for r in ranges]

    def _sequence_check_order(self, sequence, prefix, suffix, dates):
        """A number must not be dated after a higher number."""
        problems = []
        previous_number = previous_date = None
        for number in sorted(n for n in dates if dates[n]):
            date = dates[number]
            if previous_date and date < previous_date:
                problems.append(
                    _(
                        "Number %(name)s is dated %(date)s, before %(prev_name)s "
                        "dated %(prev_date)s."
                    )
                    % {
                        "name": self._sequence_check_name(
                            sequence, prefix, suffix, number
                        ),
                        "date": fields.Date.to_string(date),
                        "prev_name": self._sequence_check_name(
                            sequence, prefix, suffix, previous_number
                        ),
                        "prev_date": fields.Date.to_string(previous_date),
                    }
                )
            else:
                previous_number, previous_date = number, date
        if len(problems) > MAX_ORDER_PROBLEMS:
            more = len(problems) - MAX_ORDER_PROBLEMS
            problems = problems[:MAX_ORDER_PROBLEMS]
            problems.append(_("... and %s more numbers out of date order.") % more)
        return problems

    def _sequence_check_group(self):
        """Group self by register: {key: moves}"""
        groups = defaultdict(lambda: self.env["account.move"])
        for move in self:
            key = move._sequence_check_key()
            if key:
                groups[key] |= move
        return groups

    def _sequence_check_posting_problems(self):
        """Problems for the registers of the moves about to be posted,
        including the numbers they are going to get.
        :return: {register label: [problems]}"""
        result = {}
        for key, moves in self._sequence_check_group().items():
            sequence, date_range = key[0], key[1]
            next_number = (date_range or sequence).number_next_actual
            new_numbers = {}
            for move in moves.filtered(lambda m: not m.name or m.name == "/"):
                new_numbers[next_number] = move._sequence_check_date()
                next_number += 1
            problems = self._sequence_check_problems(key, new_numbers)
            if problems:
                result[self._sequence_check_label(key)] = problems
        return result

    def _sequence_check_existing_problems(self):
        """Problems for the registers of already numbered moves.
        :return: {register label: [problems]}"""
        result = {}
        for key in self._sequence_check_group():
            problems = self._sequence_check_problems(key)
            if problems:
                result[self._sequence_check_label(key)] = problems
        return result

    def _sequence_check_label(self, key):
        sequence, date_range, prefix, suffix = key
        if date_range:
            return "%s (%s - %s)" % (
                sequence.name,
                fields.Date.to_string(date_range.date_from),
                fields.Date.to_string(date_range.date_to),
            )
        return sequence.name

    def _sequence_check_format(self, problems):
        """{label: [problems]} -> HTML"""
        html = Markup()
        for label, lines in problems.items():
            html += Markup("<p><strong>%s</strong></p><ul>%s</ul>") % (
                label,
                Markup().join(Markup("<li>%s</li>") % escape(line) for line in lines),
            )
        return html
