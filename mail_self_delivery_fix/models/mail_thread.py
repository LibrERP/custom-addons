# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import email
import email.policy
import logging
from xmlrpc import client as xmlrpclib

from odoo import api, models
from odoo.tools import SQL

_logger = logging.getLogger(__name__)


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    @api.model
    def message_process(self, model, message, custom_values=None,
                        save_original=False, strip_attachments=False,
                        thread_id=None):
        """ Copy of ``mail.thread.message_process`` (Odoo 18) where the
        duplicate check ignores the messages sent by this database, so that an
        email sent by Odoo to one of its own aliases is processed.

        Only the duplicate check and the route filtering differ from core.
        """
        if isinstance(message, xmlrpclib.Binary):
            message = bytes(message.data)
        if isinstance(message, str):
            message = message.encode('utf-8')
        message = email.message_from_bytes(message, policy=email.policy.SMTP)

        msg_dict = self.message_parse(message, save_original=save_original)
        if strip_attachments:
            msg_dict.pop('attachments', None)

        msg_id = msg_dict.get('message_id')
        existing = self.env['mail.message'].sudo().search([('message_id', '=', msg_id)])
        received = existing.filtered(lambda m: m.message_type == 'email')
        # messages with this Message-Id created by this database (outgoing copy)
        self_sent = existing - received
        is_duplicate = bool(received)
        if not is_duplicate and msg_id:
            # Synchronize concurrent transactions for the same message_id to make the duplicate check reliable.
            self.env.cr.execute(SQL('SELECT pg_try_advisory_xact_lock(hashtext(%s))', msg_id))
            is_duplicate = not self.env.cr.fetchone()[0]

        if is_duplicate:
            _logger.info('Ignored mail from %s to %s with Message-Id %s: found duplicated Message-Id during processing',
                         msg_dict.get('email_from'), msg_dict.get('to'), msg_id)
            return False

        if self._detect_loop_headers(msg_dict):
            _logger.info('Ignored mail from %s to %s with Message-Id %s: reply to a bounce notification detected by headers',
                         msg_dict.get('email_from'), msg_dict.get('to'), msg_dict.get('message_id'))
            return

        routes = self.message_route(message, msg_dict, model, thread_id, custom_values)
        if self._detect_loop_sender(message, msg_dict, routes):
            return

        if self_sent:
            routes = self._self_delivery_filter_routes(routes, self_sent, msg_dict)
            if not routes:
                return False

        thread_id = self._message_route_process(message, msg_dict, routes)
        return thread_id

    @api.model
    def _self_delivery_filter_routes(self, routes, self_sent, msg_dict):
        """ Drop the routes pointing to a thread on which the outgoing copy of
        this email is already posted: delivering it there would duplicate it.
        """
        own_threads = {(m.model, m.res_id) for m in self_sent if m.model and m.res_id}
        kept = [route for route in routes if (route[0], route[1]) not in own_threads]
        if len(kept) < len(routes):
            _logger.info('Mail from %s to %s with Message-Id %s sent by this database: skipped routes to its own '
                         'thread(s) %s, %d route(s) left',
                         msg_dict.get('email_from'), msg_dict.get('to'), msg_dict.get('message_id'),
                         sorted(own_threads), len(kept))
        return kept
