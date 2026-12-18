# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Sale Order Goals',
    'version': '18.0.0.1',
    'category': 'Sale',
    'summary': """Sale Order Customization:
    - adds Sale Goals in Sale Order, Sale Order Template and Sale Order Report
    """,

    'author': 'Codebeex srl',
    'website': 'https://github.com/LibrERP/custom-addons',
    'license': 'AGPL-3',
    'depends': [
        'base',
        'sale',
        'sale_management'
    ],
    'data': [
        'views/sale_order_views.xml',
        'reports/sale_order_report.xml',
    ],
}
