# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import re

from odoo import api, models
from odoo.osv import expression

MIN_PHONE_DIGITS = 3


class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.model
    def _search_display_name(self, operator, value):
        """With context ``search_partner_by_phone``, a partner can also be
        found by its phone or mobile number. Formatting characters (spaces,
        dots, dashes, slashes, brackets) are ignored on both sides, so
        ``333 123 4567`` matches ``3331234567`` and vice versa."""
        domain = super()._search_display_name(operator, value)
        if (
            self.env.context.get('search_partner_by_phone')
            and operator in ('ilike', 'like', '=ilike', '=like', '=')
            and isinstance(value, str)
            and len(re.sub(r'\D', '', value)) >= MIN_PHONE_DIGITS
            and re.fullmatch(r'[\d\s+./()\-]+', value.strip())
        ):
            domain = expression.OR([domain, [('phone_mobile_search', operator, value)]])
        return domain
