# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Mail - Accept Emails Sent From The Same Database',
    'version': '18.0.1.0.0',
    'category': 'Productivity/Discuss',
    'summary': 'Do not discard as duplicate an incoming email that was '
               'sent by this same database to one of its own aliases.',
    'description': """
Mail - Accept Emails Sent From The Same Database
================================================

Standard ``mail.thread.message_process`` discards an incoming email when a
``mail.message`` with the same ``Message-Id`` already exists. When Odoo sends
an email (chatter, composer, ...) to an alias of the **same database**
(helpdesk, CRM, ...) the outgoing ``mail.message`` already holds that
``Message-Id``, so the email is dropped as "duplicated Message-Id" and no
ticket / lead is created.

The fix
-------

* An email is a duplicate only if a message with the same ``Message-Id`` was
  already **received** (``message_type = 'email'``). Messages sent by this
  database (comment, outgoing email, notification, ...) do not count.
* Loop guard: the email is never routed back to the thread its outgoing copy
  was posted on (that would post the same message twice there).
* The advisory lock protecting concurrent processing of the same
  ``Message-Id`` is kept.
""",
    'author': 'Codebeex srl',
    'website': 'https://github.com/LibrERP/custom-addons',
    'license': 'AGPL-3',
    'depends': [
        'mail',
    ],
    'installable': True,
    'application': False,
}
