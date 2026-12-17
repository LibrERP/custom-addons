# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

MAIL = """Return-Path: <sender@example.com>
To: receiver@example.com
From: Sender <sender@example.com>
Subject: {subject}
Message-Id: {msg_id}
{extra}MIME-Version: 1.0
Content-Type: text/plain; charset=utf-8

Hello
"""


@tagged('post_install', '-at_install')
class TestMailSelfDelivery(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Partner = cls.env['res.partner']
        cls.origin = cls.Partner.create({'name': 'Origin Thread'})

    def _process(self, subject, msg_id, extra=''):
        mail = MAIL.format(subject=subject, msg_id=msg_id, extra=extra)
        return self.env['mail.thread'].sudo().message_process('res.partner', mail)

    def _post_outgoing(self, msg_id):
        """ Simulate an email sent by this database: outgoing copy stored
        as a chatter comment with the Message-Id used for sending. """
        message = self.origin.message_post(body='Outgoing', message_type='comment')
        message.message_id = msg_id
        return message

    @mute_logger('odoo.addons.mail.models.mail_thread',
                 'odoo.addons.mail_self_delivery_fix.models.mail_thread')
    def test_self_sent_email_is_processed(self):
        self._post_outgoing('<self-sent-1@odoo.test>')
        self._process('Self Sent Ticket', '<self-sent-1@odoo.test>')
        new = self.Partner.search([('name', '=', 'Self Sent Ticket')])
        self.assertEqual(len(new), 1, 'Email sent by this database must be processed')

        # fetched again: now it is a real duplicate
        self._process('Self Sent Ticket', '<self-sent-1@odoo.test>')
        self.assertEqual(self.Partner.search_count([('name', '=', 'Self Sent Ticket')]), 1)

    @mute_logger('odoo.addons.mail.models.mail_thread')
    def test_received_duplicate_is_ignored(self):
        self._process('Real Dup', '<real-dup@external.test>')
        self._process('Real Dup', '<real-dup@external.test>')
        self.assertEqual(self.Partner.search_count([('name', '=', 'Real Dup')]), 1)

    @mute_logger('odoo.addons.mail.models.mail_thread',
                 'odoo.addons.mail_self_delivery_fix.models.mail_thread')
    def test_not_routed_back_to_own_thread(self):
        parent = self.origin.message_post(body='Parent', message_type='comment')
        parent.message_id = '<parent@odoo.test>'
        self._post_outgoing('<self-sent-2@odoo.test>')
        count = len(self.origin.message_ids)
        result = self._process('Loop Back', '<self-sent-2@odoo.test>',
                               extra='References: <parent@odoo.test>\n')
        self.assertFalse(result)
        self.assertEqual(len(self.origin.message_ids), count, 'Must not be posted again on its own thread')
