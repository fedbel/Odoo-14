from datetime import timedelta
from dateutil.relativedelta import relativedelta
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError, AccessError, MissingError
import logging


_logger = logging.getLogger(__name__)

class AmendmentRequest(models.Model):
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _name = "amendment.request"
    _description = "Amendment Request"
    _rec_name = "amendment_title"
    _order = "request_date desc"

    
    #########################
    #Fields
    #########################
    
    active = fields.Boolean('Active', default=True)

    is_legacy = fields.Boolean('Legacy Document', tracking=True)

    legacy_reference = fields.Char('Legacy Reference', tracking=True)    
    
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('structure', 'Structure Validation'),
            ('legal', 'Legal Validation'),
            ('finance', 'Finance Validation'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ], 
        string='Status', index=True, readonly=False, copy=False, default='draft', tracking=True,
        group_expand='_group_expand_states',
        help="""* When the request is created the status is \'Draft\'
                \n* The request is then under verification by different structures and the status is \'Validation\'.
                \n* If the request is confirmed then status is set to \'Approved\'.
                \n* When a user rejects the request the status is \'Rejected\'."""
    )
    
    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today, 
    )
    
    user_id = fields.Many2one(
        comodel_name="res.users",
        string="User",
        index=True,
        default=lambda self: self.env.user,
        ondelete='cascade'
    )

    allowed_user_ids = fields.Many2many(
        "res.users",
        string="Allowed Users",
        default=lambda self: [(6, 0, [self.env.uid])],
        store=True, 
        readonly=False,
        traking=True,
        help="Users who can access a row, in addition to the requestor."
    )

    department_id = fields.Many2one(
        "hr.department",
        string="Structure",
        default=lambda self: self.env.user.department_id.id,
        required=True,
        tracking=True,
        ondelete='cascade',

    )
    
    contract_id = fields.Many2one(
        "legal.contract",
        string="Contract",
        required=True,
        tracking=True,
        ondelete='cascade'
    )
    
    partner_id = fields.Many2one(
        'res.partner',
        string='Partner',
        compute='_compute_partner_id',
        store=True,
        readonly=False, 
        required=True,
        tracking=True,
    )
    
    amendment_title = fields.Char(
        string="Amendment Title",
        required=True,
        tracking=True,
    )
    
    amendment_purpose = fields.Text(
        string="Purpose Of the Amendment",
        tracking=True,
        required=True,
    )

    supplier_evaluation = fields.Text(
        string="Supplier's Performance Evaluation",
        tracking=True,
    )
    amount_change = fields.Boolean(
        "Amount Change",
        tracking=True,
    )

    extension = fields.Boolean(
        "Extension",
        tracking=True,
    )
    amendment_amount = fields.Float(
        string="Untaxed Amount",
        tracking=True,
    )

    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id.id
    )
    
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
    
    start_date = fields.Date(
        "Start Date",
        default = fields.Date.context_today, 
    )

    end_date = fields.Date(
        "End Date",
        related='contract_id.end_date',
        readonly=False,
    )

    amendment_period = fields.Char(
        string='Amendment Period',
        compute="_compute_amendment_period",
    )
    observation = fields.Text(
        string="Additional Information",
    )
    
    structure_sign_date = fields.Date(
        string="Structure Validation Date",
    )
    legal_sign_date = fields.Date(
        string="Legal Validation Date",
    )
    finance_sign_date = fields.Date(
        string="Finance Validation Date",
    )
    dg_sign_date = fields.Date(
        string="DG Validation Date",
    )
    
    order_number = fields.Char(
        string='Amendment Request Order', 
        default=lambda self: _('New'),        
        readonly=True, 
        copy=False
    )

    refuse_reason_id = fields.Many2one('refuse.reason', string='Refuse Reason', tracking=True)

    is_regulatory_requirement = fields.Boolean(string="National Regulatory Requirement", tracking=True)
    
    amendment_percentage = fields.Float('Amendment %', compute='_compute_amendment_percentage', store=True)

    exceeds_threshold = fields.Boolean('Exceeds 30%', compute='_compute_exceeds_threshold', store=True)
    
    @api.depends('start_date', 'end_date')
    def _compute_amendment_period(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date > record.end_date:
                    raise ValidationError(_('Start date should not be greater than end date.'))

                delta = relativedelta(record.end_date, record.start_date)

                if delta.years > 0:
                    if delta.months > 0:
                        record.amendment_period = "{} an(s), {} mois".format(delta.years, delta.months)
                    else:
                        record.amendment_period = "{} an(s)".format(delta.years)
                
                elif delta.months > 0:
                    if delta.days > 0:
                        record.amendment_period = "{} mois, {} jour(s)".format(delta.months, delta.days)
                    else:
                        record.amendment_period = "{} mois".format(delta.months)
                else:
                    # If less than a month, display the difference in days
                    days_difference = (record.end_date - record.start_date).days
                    record.amendment_period = "{} jour(s)".format(days_difference)
            else:
                record.amendment_period = "0 jours"

    @api.depends('contract_id')
    def _compute_partner_id(self):
        for record in self:
            record.partner_id = record.contract_id.partner_id if record.contract_id else False

    @api.depends('amount_change', 'extension', 'amendment_amount', 'contract_id.contract_amount')
    def _compute_amendment_percentage(self):
        for record in self:
            percentage = 0.0

            contract_amount = record.contract_id.contract_amount or 0.0
            amendment_amount = record.amendment_amount or 0.0

            if (record.amount_change or record.extension) and contract_amount > 0:
                percentage = (amendment_amount / contract_amount) * 100

            record.amendment_percentage = percentage


    @api.depends('amendment_percentage')
    def _compute_exceeds_threshold(self):
        for record in self:
            record.exceeds_threshold = record.amendment_percentage > 30

    # private methods
    def get_approval_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/amendment/request/approve/{self.id}"

    def get_rejection_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/amendment/request/reject/{self.id}"

    def get_request_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/web#id={self.id}&model={self._name}&view_type=form"

    def send_gm_approval_email(self):
        try:
            odoobot = self.env.ref('base.partner_root')
            email_from = odoobot.email
            dg_dep_id = int(self.env['ir.config_parameter'].sudo().get_param('clm.gm_department_id', 0))
            gm_mail = self.env['hr.department'].browse(dg_dep_id).manager_id.work_email if dg_dep_id else False
            email_values = {
                'email_from': email_from,
                'email_to': gm_mail
            }
            template = self.env.ref('clm.email_template_amendment_request')
            if not template:
                _logger.error("Email template 'clm.email_template_amendment_request' not found.")
                return
            
            template.sudo().send_mail(self.id, force_send=True, email_values=email_values)
        except Exception as e:
            _logger.error(f"Error occured while sending email for the general manager: {e}")


    def _check_is_manager(self):
        if self.department_id.manager_id:
            if self.department_id.manager_id.id != self.env.user.employee_id.id:
                raise ValidationError(_("Only the manager of the requesting department can confirm this request."))
        else:
            raise ValidationError(_("Validation Failed. No manager is assigned to {}").format(self.department_id.name))
    
    def _check_is_group_member(self, group_xml_id):
        group = self.env.ref(group_xml_id)
        if not self.env.user.has_group(group_xml_id):
            raise AccessError(_("Only members of the group %s can perform this action.") % group.name)
    
    def _group_expand_states(self, states, domain, order):
        return [key for key, val in type(self).state.selection]
    
    def _notify_legal_for_validation(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        state = 'structure'
        
        amendments = self.search([('state', '=', state)])

        legal_users = self.env.ref('clm.group_legal_manager').users

        odoobot = self.env.ref('base.user_root', raise_if_not_found=False)
        
        if amendments:
            for amendment in amendments:
                amendment_request_url = f"{base_url}/web#id={amendment.id}&model={self._name}"
                mail_values = {
                    'email_from': odoobot.email,
                    'email_to': ','.join([user.work_email for user in legal_users if user.work_email]),
                    'subject': _("Amendment Request Approval %s") % (amendment.order_number),
                    'body_html':  f"""
                        <p>Dear all,</p>
                        <p>
                            The amendment request <strong>{amendment.order_number}</strong> is now in <strong>{amendment.state}</strong> state, awaiting your approval.
                        
                        </p>
                        <p>Kindly review the it for further validation.</p>
                        <p>
                            <a href="{amendment_request_url}" style="
                                display: inline-block;
                                background-color: #875a7b;
                                color: #fff;
                                padding: 8px 16px 8px 16px;
                                text-decoration: none;
                                border-radius: 5px;
                                font-weight: bold;">
                                View Request
                            </a>
                        </p>
                        <p>Best regards.</p>
                    """,
                    }
                    
                try:
                    self.env['mail.mail'].sudo().create(mail_values).send()
                except Exception as e:
                    _logger.error(
                        f"Error notifying legal users for amendment request {amendment.order_number}: {e}"
                    )  
        else:
            _logger.info(f"No amendments found in state: {state}")
    
    
    def _notify_finance_for_validation(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        state = 'legal'
        
        amendments = self.search([('state', '=', state)])

        finance_users = self.env.ref('clm.group_finance_manager').users

        odoobot = self.env.ref('base.user_root', raise_if_not_found=False)
        
        if amendments:
            for amendment in amendments:
                amendment_request_url = f"{base_url}/web#id={amendment.id}&model={self._name}"
                mail_values = {
                    'email_from': odoobot.email,
                    'email_to': ','.join([user.work_email for user in finance_users if user.work_email]),
                    'subject': _("Amendment Request Approval %s") % (amendment.order_number),
                    'body_html':  f"""
                        <p>Dear all,</p>
                        <p>
                            The amendment request <strong>{amendment.order_number}</strong> is now in <strong>{amendment.state}</strong> state, awaiting your approval.
                        
                        </p>
                        <p>Kindly review the it for further validation.</p>
                        <p>
                            <a href="{amendment_request_url}" style="
                                display: inline-block;
                                background-color: #875a7b;
                                color: #fff;
                                padding: 8px 16px 8px 16px;
                                text-decoration: none;
                                border-radius: 5px;
                                font-weight: bold;">
                                View Request
                            </a>
                        </p>
                        <p>Best regards.</p>
                    """,
                    }
                    
                try:
                    self.env['mail.mail'].sudo().create(mail_values).send()
                except Exception as e:
                    _logger.error(
                        f"Error notifying finance users for amendment request {amendment.order_number}: {e}"
                    )  
        else:
            _logger.info(f"No amendments found in state: {state}")
    
    def _notify_general_manager_for_validation(self):
        state = 'finance'
        requests = self.search([('state', '=', state)])
        if requests:
            for request in requests:
                try:
                    request.send_gm_approval_email()
                except Exception as e:
                    _logger.error(
                        f"Error notifying the GM for amendment request {request.order_number}: {e}"
                    )  
        else:
            _logger.info(f"No amendment requests were found in state: {state}")

    def _notify_structure_manager(self):
        """Notify structure's manager by email when an amendment request is created."""
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        odoobot = self.env.ref('base.partner_root')
        for rec in self:
            amendment_request_url = f"{base_url}/web#id={rec.id}&model={self._name}"
            manager = rec.department_id.manager_id
            if not manager or not manager.work_email:
                continue

            mail_values = {
                'subject': _("New Amendment Request: %s") % (rec.order_number),
                'body_html':  f"""
                            <p>Dear all,</p>
                            <p>A new <strong>amendment request</strong> has been created and assigned to your structure.</p>
                            <p>Kindly review it for further validation.</p>
                            <p>
                                <a href="{amendment_request_url}" style="
                                    display: inline-block;
                                    background-color: #875a7b;
                                    color: #fff;
                                    padding: 8px 16px 8px 16px;
                                    text-decoration: none;
                                    border-radius: 5px;
                                    font-weight: bold;">
                                    View Request
                                </a>
                            </p>
                            <p>Best regards.</p>
                        """,
                'email_from': odoobot.email,
                'email_to': manager.work_email
            }
            try:
                self.env['mail.mail'].sudo().create(mail_values).send()
            except Exception as e:
                    _logger.error(
                        f"Error notifying {manager.name} for amendment request {rec.order_number}: {e}"
                    )  


    
    # crud methods
    @api.model
    def create(self, vals):
        if vals.get('order_number', _('New')) == _('New'):
            vals['order_number'] = self.env['ir.sequence'].next_by_code('amendment.request') or _('New')
        record = super(AmendmentRequest, self).create(vals)
        if record.state == 'draft':
            record._notify_structure_manager()

        return record

    
    def write(self, vals):
        if 'state' in vals:
            today = fields.Date.today()
            new_state = vals['state']

            allowed_transitions =  {
                'draft': ['structure', 'approved'],
                'structure': ['legal', 'rejected'],
                'legal': ['finance', 'rejected'],
                'finance': ['approved', 'rejected'],
                'rejected': ['draft'],
            }
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            odoobot = self.env.ref('base.partner_root')
            
            for rec in self:
                current_state = rec.state

                if current_state == new_state:
                    continue

                if new_state not in allowed_transitions.get(current_state, []):
                    raise UserError(_("Transition from '%s' to '%s' is not allowed.") % (current_state, new_state))

                # transition logic
                if current_state == 'draft' and new_state == 'structure':
                    rec._check_is_manager()
                    rec.structure_sign_date = today
                    
                    legal_users = self.env.ref('clm.group_legal_manager').sudo().users
                    amendment_request_url = f"{base_url}/web#id={rec.id}&model={self._name}"
                    mail_values = {
                        'email_from': odoobot.email,
                        'email_to': ','.join([user.work_email for user in legal_users if user.work_email]),
                        'subject': _("Amendment Request Approval %s") % (rec.order_number),
                        'body_html':  f"""
                                    <p>Dear all,</p>
                                    <p>
                                        The amendment request <strong>{rec.order_number}</strong> is now in <strong>{new_state}</strong> state, awaiting your approval.
                                    
                                    </p>
                                    <p>Kindly review the it for further validation.</p>
                                    <p>
                                        <a href="{amendment_request_url}" style="
                                            display: inline-block;
                                            background-color: #875a7b;
                                            color: #fff;
                                            padding: 8px 16px 8px 16px;
                                            text-decoration: none;
                                            border-radius: 5px;
                                            font-weight: bold;">
                                            View Request
                                        </a>
                                    </p>
                                    <p>Best regards.</p>
                                """,
                    }
                    try:
                        self.env['mail.mail'].sudo().create(mail_values).send()
                    except Exception as e:
                            _logger.error(
                                f"Error notifying legal users for amendment request {rec.order_number}: {e}"
                            )  
                    for user in legal_users:
                        rec.activity_schedule(
                            'mail.mail_activity_data_todo', today, user_id=user.id,
                            summary=_("To approve / À approuver: %s") % rec.order_number,
                        )

                elif current_state == 'structure' and new_state == 'legal':
                    rec._check_is_group_member('clm.group_legal_manager')
                    rec.legal_sign_date = today

                    finance_users = self.env.ref('clm.group_finance_manager').sudo().users
                    for user in finance_users:
                        rec.activity_schedule(
                            'mail.mail_activity_data_todo', today, user_id=user.id,
                            summary=_("To approve / À approuver: %s") % rec.order_number,
                        )

                    amendment_request_url = f"{base_url}/web#id={rec.id}&model={self._name}"
                    mail_values = {
                        'email_from': odoobot.email,
                        'email_to': ','.join([user.work_email for user in finance_users if user.work_email]),
                        'subject': _("Amendment Request Approval %s") % (rec.order_number),
                        'body_html':  f"""
                                    <p>Dear all,</p>
                                    <p>
                                        The amendment request <strong>{rec.order_number}</strong> is now in <strong>{new_state}</strong> state, awaiting your approval.
                                    
                                    </p>
                                    <p>Kindly review the it for further validation.</p>
                                    <p>
                                        <a href="{amendment_request_url}" style="
                                            display: inline-block;
                                            background-color: #875a7b;
                                            color: #fff;
                                            padding: 8px 16px 8px 16px;
                                            text-decoration: none;
                                            border-radius: 5px;
                                            font-weight: bold;">
                                            View Request
                                        </a>
                                    </p>
                                    <p>Best regards.</p>
                                """,
                    }
                    try:
                        self.env['mail.mail'].sudo().create(mail_values).send()
                    except Exception as e:
                            _logger.error(
                                f"Error notifying legal users for amendment request {rec.order_number}: {e}"
                            )

                elif current_state == 'legal' and new_state == 'finance':
                    rec._check_is_group_member('clm.group_finance_manager')
                    rec.finance_sign_date = today
                    rec.send_gm_approval_email()

                elif current_state == 'finance' and new_state == 'approved':
                    rec._check_is_group_member('clm.group_general_manager')
                    rec.dg_sign_date = today

                elif current_state == 'finance' and new_state == 'rejected':
                    rec._check_is_group_member('clm.group_general_manager')

                elif current_state == 'rejected' and new_state == 'draft':
                    rec.refuse_reason_id = False

        return super(AmendmentRequest, self).write(vals)


    
    # constraints methods
    @api.constrains('order_number')
    def _check_unique_order_number(self):
        for record in self:
            if self.sudo().search([('order_number', '=', record.order_number), ('id', '!=', record.id)]):
                raise ValidationError(_("Order Number must be unique!"))
    
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date > record.end_date:
                    raise ValidationError(_('Start date must be earlier than end date.'))
    
    # @api.constrains('amount_change','amendment_amount', 'contract_id')
    # def _check_amount_limit(self):
    #     for record in self:
    #         if not record.is_regulatory_requirement and not record.has_emergency_report:

    #             if record.amount_change:
    #                 if record.amendment_amount <= 0:
    #                     raise ValidationError(_("Amount must be greater than 0."))
    #                 if record.contract_id and record.amendment_amount > 0.3 * record.contract_id.contract_amount:
    #                     raise ValidationError(_("Amendment amount cannot exceed 30% of the original contract amount."))
                
        
    @api.constrains('payment_period')
    def _check_payment_period(self):
        for rec in self:
            if self.amount_change:
                if self.payment_period <= 0:
                    raise ValidationError(_("Payment Period must be greater than 0."))
        
    # action methods
    
    def action_amendment_request_draft(self):
        return self.write({'state': 'draft'})

    def action_amendment_request_structure(self):
        self.structure_sign_date = fields.Date.today()
        return self.write({'state': 'structure'})

    def action_amendment_request_legal(self):
        self.legal_sign_date = fields.Date.today()
        return self.write({'state': 'legal'})

    def action_amendment_request_finance(self):
        self.finance_sign_date = fields.Date.today()
        return self.write({'state': 'finance'})
    

    def action_amendment_request_approve(self):
        self.dg_sign_date = fields.Date.today()
        return self.write({'state': 'approved'})

    def action_approve_request_draft(self):
        if self.is_legacy:
            return self.write({'state': 'approved'})
        else:
            raise UserError(_('Only legacy document(s) could be activated from draft state.'))
    
    def action_request_reject_by_mail(self):
        return self.write({'state': 'rejected'})
    
    def action_amendment_request_reject(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Refuse Reason'),
            'res_model': 'legal.refuse.reason',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_amendment_request_id': self.id,
                'active_model': self._name 
                },
        }
    
    def action_create_amendment(self):
        existing_amendment = self.env['legal.contract.amendment'].search([('request_id', '=', self.id)], limit=1)
        if existing_amendment:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Existing Amendment',
                'res_model': 'legal.contract.amendment',
                'res_id': existing_amendment.id,
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }
        context = {
            'default_request_id': self.id,
            'default_contract_id': self.contract_id.id,
            'default_department_id': self.department_id.id,
            'default_partner_id': self.partner_id.id,
            'default_requesting_user_id': self.user_id.id,
            'default_allowed_user_ids': [(6, 0, [self.user_id.id])],
            'default_amendment_title': self.amendment_title,
            'default_amount_change': self.amount_change,
            'default_amendment_amount': self.amendment_amount,
            'default_payment_terms': self.payment_terms,
            'default_payment_period': self.payment_period,
            'default_start_date': self.start_date,
            'default_end_date': self.end_date,
            'default_is_legacy': self.is_legacy,
        }
        _logger.info("Creating contract. Contract type: %s", self.amendment_title)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Amendment',
            'res_model': 'legal.contract.amendment',
            'view_mode': 'form',
            'view_type': 'form',
            'context': context,
            'target': 'current',
        }
    
    def action_view_contract(self):
        existing_amendment = self.env['legal.contract.amendment'].search([('request_id', '=', self.id)], limit=1)
        
        if existing_amendment:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Existing Amendment',
                'res_model': 'legal.contract.amendment',
                'res_id': existing_amendment.id,
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }
        else:
            raise MissingError(_('Amendment has not been created yet.'))