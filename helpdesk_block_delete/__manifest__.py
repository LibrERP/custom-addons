# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Helpdesk Block Delete',
    'version': '18.0.0.1',
    'category': 'Helpdesk',
    'summary': 'Block deletion of helpdesk tickets; auto-delete spam tickets after 7 days',
    'author': 'Codebeex srl',
    'website': 'https://github.com/LibrERP/custom-addons',
    'license': 'AGPL-3',
    'depends': [
        'base',
        'helpdesk'
    ],
    'data': [
        'data/ir_cron.xml',
        'views/ticket_views.xml',
    ],
}
