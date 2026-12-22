# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Invoice sequence check',
    'version': '16.0.0.4',
    'category': 'Accounting',
    'summary': 'Warn about holes and out-of-order dates in invoice numbering',
    'description': """
Checks that invoice numbers are progressive, with no holes (e.g. left by a
deleted invoice) and no number dated before a lower one.

* When an invoice is confirmed from its form, problems are shown in a dialog:
  the user can confirm anyway or go back and fix them.
* The Export Electronic Invoice wizard shows the same problems as an alert at
  the top: the user can export anyway or cancel.
* The journal form shows the next number of its sequences for the current
  period, editable by accounting managers (who have no access to sequences).
    """,
    'author': 'Codebeex srl',
    'website': 'https://github.com/LibrERP/custom-addons',
    'license': 'AGPL-3',
    'depends': [
        'account',
        'account_move_name_sequence',
        'l10n_it_fatturapa_out',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizard/account_move_sequence_check_wizard_views.xml',
        'wizard/wizard_export_fatturapa_views.xml',
        'views/account_move_views.xml',
        'views/account_journal_views.xml',
    ],
}
