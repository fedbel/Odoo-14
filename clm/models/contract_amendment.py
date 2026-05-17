from odoo import api, fields, models, _
from datetime import datetime, timedelta
from num2words import num2words
from odoo.exceptions import UserError, ValidationError
from odoo.tools import date_utils
import logging
_logger = logging.getLogger(__name__)

class LegalContractAmendment(models.Model):
    _name = 'legal.contract.amendment'
    _inherit = ['mail.thread', 'mail.activity.mixin'] 
    _description = 'Legal Contract Amendment'
    _order = 'start_date desc'
    _rec_name = 'order_number'

    active = fields.Boolean('Active', default=True)
    
    is_legacy = fields.Boolean('Legacy Document', tracking=True)

    legacy_reference = fields.Char('Legacy Reference', tracking=True)    
    
    request_id = fields.Many2one(
        'amendment.request', 
        string='Amendment Request', 
        required=True,
        readonly=True,
        ondelete='cascade'
    )

    requesting_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Requesting User",
    )
    
    allowed_user_ids = fields.Many2many(
        "res.users",
        string="Allowed Users",
        store=True, 
        readonly=False,
    )

    contract_id = fields.Many2one(
        'legal.contract',
        string='Contract',
        required=True,
        ondelete='cascade',
        tracking=True
    )

    partner_id = fields.Many2one(
        'res.partner',
        string='Partner',
        required=True,
        tracking=True,
    )

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('review', 'Review'),
            ('reopened', 'Reopened'),
            ('validated', 'Validated'),
            ('active', 'Active'),
            ('expired', 'Expired'),
            ('cancelled', 'Cancelled'),
        ],
        string='State',
        default='draft',
        tracking=True
    )
    
    contract_version_id = fields.Many2one(
        'legal.contract.version',
        string='Contract Version',
        ondelete='cascade'
    )

    department_id = fields.Many2one(
        "hr.department",
        string="Structure",
    )
         
    order_number = fields.Char(
        string='Amendment Order',
        default=lambda self: _('New'),
        readonly=True,
    )

    amendment_title = fields.Char(
        string="Amendment Title",
        required=True,
        tracking=True,
    )

    template_id = fields.Many2one(
        'legal.contract.template', 
        ondelete='cascade',
        tracking=True,
    )

    is_external = fields.Boolean(string='External')

    amendment_number = fields.Integer(
        related='contract_id.legal_amendment_count',
    )

    start_date = fields.Date(
        'Start Date',
        tracking=True,
        required=True
    )

    end_date = fields.Date(
        'End Date',
        tracking=True, 
        required=True
    )

    effective_date = fields.Date(
        'Effective Date',
        tracking=True, 
    )
    notice_period = fields.Integer(
        string='Notice Period',
        help='Add expiry notice in days.',
        default=60,
    )

    notice_date = fields.Date(
        string='Reminder Date', 
        compute='_compute_notice_date',
        store=True,
    )

    amount_change =  fields.Boolean(
        "Amount change",
        readonly=True,
        tracking=True,

    )
    
    amendment_amount = fields.Float(
        string="Untaxed Amount",
        readonly=True,
        tracking=True,
    )
    
    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id.id
    )

    vat = fields.Float(
        string='VAT (%)', default=0.0 )

    amount_ttc = fields.Float(
        string='Total Incl. Tax (TTC)', compute='_compute_amount_ttc', store=True, tracking=True)


    payment_terms = fields.Selection(
        [
            ("transfer","Transfer"),
            ("certified_check","Certified Check"),
            ("transfer_check","Transfer or Check"),
        ],
        string="Payment Terms",
        tracking=True,
    )
    
    payment_period = fields.Integer(
        string="Payment Period",
        tracking=True,
    )

    amount_in_letters = fields.Char(
        string="Amount in Letters",
        compute="_compute_amount_in_letters",
    )

    review_period = fields.Integer(
        string="Review Period",
        required=True,
        #default=1,
        tracking=True
    )

    review_start_date = fields.Date()

    review_end_date = fields.Date(
        compute='_compute_review_end_date',
        store=True
    )

    reminder_date = fields.Date(
        compute='_compute_review_reminder_date',
        store=True
    )

    amendment_validation_date = fields.Date(string='Validation Date')

    cancel_reason_id = fields.Many2one('refuse.reason', string='Cancel Reason', tracking=True)

    @api.constrains('review_period')
    def _check_review_period(self):
        for rec in self:
            if rec.review_period <= 0:
                raise ValidationError(_("Review period must be greater than 0."))
            
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date > record.end_date:
                    raise ValidationError(_('Start date must be earlier than end date.'))
    

    @api.depends('amendment_amount')
    def _compute_amount_in_letters(self):
        for amendment in self:
            amendment.amount_in_letters = num2words((amendment.amendment_amount), lang='fr')

    @api.depends('amendment_amount', 'vat')
    def _compute_amount_ttc(self):
        for rec in self:
            if rec.amount_change:
                amount = rec.amendment_amount or 0.0
                vat = rec.vat or 0.0
                rec.amount_ttc = amount + (amount * vat / 100)


    @api.depends('review_period','review_start_date')
    def _compute_review_end_date(self):
        for amendment in self:
            if amendment.review_start_date:
                if amendment.review_period:
                    amendment.review_end_date = date_utils.add(amendment.review_start_date, days=amendment.review_period)
            _logger.info("Computed review_end_date:", amendment.review_end_date)

    @api.depends('end_date', 'notice_period')
    def _compute_notice_date(self):
        for amendment in self:
            if amendment.end_date and amendment.notice_period:
                amendment.notice_date = fields.Date.subtract(amendment.end_date, days=amendment.notice_period)
            else:
                amendment.notice_date = None



    
    @api.model
    def create(self, vals):
        
        if vals.get('order_number', _('New')) == _('New'):
            vals['order_number'] = self.env['ir.sequence'].next_by_code('legal.contract.amendment') or _('New')
        amendment = super(LegalContractAmendment, self).create(vals)
        
        if amendment.contract_id:
            amendment.contract_id._create_version()
        
        return amendment
    
    
    def write(self, vals):
        result = super(LegalContractAmendment, self).write(vals)
        if 'contract_id' in vals:
            for amendment in self:
                amendment.contract_id._create_version()
        
        return result
    

    def action_request_change(self):
        self.message_post(
                body=_("Contract set back to draft following a change request."),
                message_type='notification'
            )
        return self.write({'state': 'draft'})
    
    def action_amendment_draft(self):
        return self.write({'state': 'draft'})
    

    def action_send_for_review(self):
        if self.template_id:
            self.review_start_date = fields.Date.today()
            self._compute_review_end_date()
            legal_users = self.env.ref('clm.group_legal_manager').users
            
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            amendment_url = f"{base_url}/web#id={self.id}&model={self._name}"
            
            if self.requesting_user_id and self.requesting_user_id not in self.allowed_user_ids:
                self.activity_schedule(
                        'mail.mail_activity_data_todo', 
                        self.review_end_date, 
                        user_id=self.requesting_user_id.id,
                        summary=_('Amendment Draft Review.'))
            if self.allowed_user_ids:
                for user in self.allowed_user_ids:
                    self.activity_schedule(
                        'mail.mail_activity_data_todo', 
                        self.review_end_date, 
                        user_id=user.id,
                        summary=_('Contract Draft Review.'))
                
            try:
                odoobot = self.env.ref('base.partner_root')
                email_values = {
                    'subject': f"Amendment draft review - {self.order_number}",
                    'email_from': odoobot.email,
                    'email_to': self.requesting_user_id.work_email,
                    'email_cc': ','.join([user.work_email for user in legal_users if user.work_email]),
                    'body_html': f"""
                        <p>Dear {self.requesting_user_id.name},</p>
                        <p>Please review the draft for the amendment titled '<strong>{self.amendment_title}</strong>'.</p>
                        <p>If no action is taken by the <strong>{self.review_end_date}</strong>, the drat will be automatically cancelled.</p>
                        <p>
                            <a href="{amendment_url}" style="
                                display: inline-block;
                                background-color: #875a7b;
                                color: #fff;
                                padding: 8px 16px 8px 16px;
                                text-decoration: none;
                                border-radius: 5px;
                                font-weight: bold;">
                                View Amendment
                            </a>
                        </p>
                        <p>Best regards.</p>
                        
                    """,
                    'state': 'outgoing',
                }
            
            
                self.env['mail.mail'].sudo().create(email_values).send()
            except Exception as e:
                _logger.error("Failed to send review notification for the amendment %s: %s", self.order_number, str(e))

            return self.write({'state': 'review'})
        else:
            raise UserError(_('Please make sure a template is defined for the amendment before sending it to review.'))
                
    def activate_amendments(self):
        _logger.info("Starting the process to activate amendments.")
        today = fields.Date.today()
        validated_amendments = self.search([
            ('state', '=', 'validated'),
            ('effective_date', '<=', today)
        ])

        if validated_amendments:
            for amendment in validated_amendments:
                try:
                    amendment.write({'state': 'active'})
                    _logger.info("amendment %s set to active state.", amendment.order_number)
                except Exception as e:
                    _logger.error("Failed to set amendment %s to active. Error: %s", amendment.order_number, str(e))    
        else:
            _logger.info("No validated amendments to activate.")
        


    def _automatic_amendment_cancellation(self):
        today = fields.Date.today()
        amendments = self.search([
            ('state', '=', 'review'),
            ('review_end_date', '<', today)
        ])

        if amendments:
            reason = self.env['refuse.reason'].search([
                ('name', '=', 'Automatic cancellation (review end date exceeded)')
            ], limit=1)

            if reason:
                for amendment in amendments:
                    amendment.write({
                        'state': 'cancelled',
                        'cancel_reason_id': reason.id
                    })

            else:
                    for amendment in amendments:
                        amendment.write({
                            'state': 'cancelled'
                        })
                        amendment.message_post( body=_( "The amendment has been automatically cancelled since the review end date was exceeded, and no action was taken." ))
        else:
            _logger.info("No amendments found, ending cancellation process.")


    def deactivate_expired_amendments(self):
        _logger.info("Starting the process to deactivate expired amendments.")
        today = fields.Date.today()

        amendments_to_expire = self.search([
            ('state', '=', 'active'),
            ('end_date', '<=', today),
            ('end_date', '!=', False),
        ])

        if amendments_to_expire:
            for amendment in amendments_to_expire:
                try:
                    amendment.write({'state': 'expired'})
                    _logger.info("Contract %s set to expired state (end date reached).", amendment.order_number)
                except Exception as e:
                    _logger.error(
                        "Failed to set contract %s to expired. Error: %s",
                        amendment.order_number, str(e)
                    )
        else:
            _logger.info("No contracts to deactivate. Process completed.")

    def action_amendment_validated(self):
        if self.department_id != self.env.user.department_id.id:
            raise ValidationError(_("Draft could only be validated by members of the structure:  %s", self.department_id.name))
        self.amendment_validation_date = fields.Date.today()
        return self.write({'state': 'validated'})
    
    def action_amendment_cancelled(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cancel Reason'),
            'res_model': 'legal.refuse.reason',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_amendment_id': self.id,
                'active_model': self._name 
                },
        }
    
    def _alert_notice_date(self):  
        today = fields.Date.today()
        amendments = self.search([('notice_date', '=', today)])
        odoobot = self.env.ref('base.partner_root')
        if amendments:
            legal_users = self.env.ref('clm.group_legal_manager').users

            if legal_users:
                base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                
                for amendment in amendments:
                    amendment_url = f"{base_url}/web#id={amendment.id}&model={self._name}&view_type=form"

                    requesting_user_email = amendment.request_id.user_id.work_email or ""
                    email_values = {
                        'subject': f"Amendment Expiry Notice - {amendment.order_number}",
                        'email_from': odoobot.email,
                        'email_to': requesting_user_email,
                        'email_cc': ','.join([user.work_email for user in legal_users if user.work_email]),
                        'body_html': f"""
                            <p>Dear all,</p>
                            <p>Please note that <strong>{amendment.notice_period}</strong> days left before the expiry date of the amendment n° <strong>{amendment.order_number}</strong>.</p>
                            <p>
                                <a href="{amendment_url}" style="
                                    display: inline-block;
                                    background-color: #875a7b;
                                    color: #fff;
                                    padding: 8px 16px 8px 16px;
                                    text-decoration: none;
                                    border-radius: 5px;
                                    font-weight: bold;">
                                    View amendment
                                </a>
                            </p>
                            <p>Best regards.</p>
                        """,
                        'state': 'outgoing',
                    }

                    try:
                        self.env['mail.mail'].sudo().create(email_values).send()
                        _logger.info("Notification sent for amendment: %s", amendment.order_number)
                    
                    except Exception as e:
                        _logger.error("Failed to send notification for amendment: %s. Error: %s", amendment.order_number, str(e))
            else:
                _logger.info("No users found in the legal manager group.")
        else:
            _logger.info("No amendments found with today's notice date.")