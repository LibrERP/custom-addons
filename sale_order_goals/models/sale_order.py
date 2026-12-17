# © 2026 Andrei Levin <andrei.levin@codebeex.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import fields, models, api


class SaleOrder(models.Model):
    _inherit = "sale.order"

    sale_goals = fields.Html(help='Obiettivi nel preventivo')

    date_order_date = fields.Date(
        string="Date",
        compute="_compute_order_date_field",
        store=True,
    )

    reference_contact = fields.Many2one(comodel_name='res.partner', string="Contatto di riferimento")

    @api.depends('date_order')
    def _compute_order_date_field(self):
        for rec in self:
            if rec.date_order:
                dt = fields.Datetime.context_timestamp(rec, rec.date_order)
                rec.date_order_date = dt.date()
            else:
                rec.date_order_date = False
