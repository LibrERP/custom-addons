# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Helpdesk Partner Phone Search',
    'version': '18.0.1.0.0',
    'category': 'Helpdesk',
    'summary': 'Search the ticket customer by phone or mobile number',
    'author': 'Codebeex srl',
    'website': 'https://www.codebeex.com',
    'license': 'AGPL-3',
    'depends': [
        'helpdesk',  # require Enterprise version
        'sms',  # res.partner inherits mail.thread.phone (phone_mobile_search)
    ],
    'data': [
        'views/helpdesk_ticket_views.xml',
    ],
    'installable': True,
}
