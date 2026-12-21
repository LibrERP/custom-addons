# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import api, fields, models


class WizardExportFatturapa(models.TransientModel):
    _inherit = "wizard.export.fatturapa"

    sequence_warning = fields.Html(readonly=True, sanitize=False)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        context = self.env.context
        if (
            "sequence_warning" in fields_list
            and context.get("active_model") == "account.move"
            and context.get("active_ids")
        ):
            moves = self.env["account.move"].browse(context["active_ids"])
            problems = moves._sequence_check_existing_problems()
            if problems:
                res["sequence_warning"] = moves._sequence_check_format(problems)
        return res
