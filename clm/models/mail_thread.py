from odoo import models

class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    def _notify_prepare_email_values(self, message, recipients_data):
        res = super()._notify_prepare_email_values(message, recipients_data)

        system_email = self.env['ir.config_parameter'].sudo().get_param(
            'mail.default.from'
        )

        user_email = self.env.user.email

        for recipient_id, email_values in res.items():

            
            if email_values.get('email_to'):

                # Force SMTP-safe sender
                email_values['email_from'] = system_email

                # Preserve reply behavior
                if user_email:
                    email_values['reply_to'] = user_email

        return res