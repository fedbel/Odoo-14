from datetime import timedelta
from dateutil.relativedelta import relativedelta
import werkzeug.urls
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError, MissingError, AccessError
import logging
import uuid

_logger = logging.getLogger(__name__)

class ContractRequest(models.Model):
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _name = "contract.request"
    _description = "Contract Request"
    _rec_name = "contract_title"
    _order = "request_date desc"

    #########################
    #Fields
    #########################
    
    # contract_id = fields.One2many(
    #     'legal.contract', 
    #     'request_id', 
    #     string='Contract',
    #     readonly=True,
    # )
    active = fields.Boolean('Active', default=True)

    is_legacy = fields.Boolean('Legacy Document', tracking=True)

    legacy_reference = fields.Char('Legacy Reference', tracking=True)    
    
    order_number = fields.Char(
        string='Contract Request Order', 
        default=lambda self: _('New'),
        readonly=False, 
        copy=False
    )

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('structure', 'Structure Validation'),
            ('legal', 'Legal Validation'),
            ('finance', 'Finance Validation'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('cancelled', 'Cancelled'),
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
        help="Users who can access a record, in addition to the requestor."
    )

    department_id = fields.Many2one(
        "hr.department",
        string="Structure",
        default=lambda self: self.env.user.department_id.id,
        required=True,
        ondelete='cascade',
        tracking=True,
    )

    contract_type = fields.Selection(
        [
            ('sale', 'Sale'),
            ('purchase', 'Purchase')
            # ('external', 'External Contract'),

        ], 
        string='Contract Type', 
        tracking=True, 
        default='sale',
        required=True,
    )

    is_external = fields.Boolean(string='External', 
                                 help= "Check this box if the contract is drafted by the contracting party.")
    
    contract_title = fields.Char(
        string="Title Of Contract",
        help="Specify the nature of the service, work or transaction and the quantity if applicable.",
        required=True,
        tracking=True,
    )
    
    contract_purpose = fields.Text(
        string="Purpose Of The Contract",
        required=True,
        tracking=True,
    )

    contracting_party_id = fields.Many2one(
        'res.partner',
        string="Contracting Party",
        help="Name of customer, supplier or service provider.",
        required=True,
        tracking=True,
        ondelete='cascade',
    )
    
    is_verified = fields.Boolean(
        related='contracting_party_id.is_verified'
    )
    
    pricing_type = fields.Selection([
        ('fixed', 'Fixed Amount'),
        ('percentage', 'Percentage Based'),
        ('unit', 'Unit Based'),
        ('service', 'Service Based'),
    ],
    string='Pricing Type', 
    tracking=True, 
    default='fixed',
    required=True,
    )

    contract_amount = fields.Float(
        string="Untaxed Amount",
        # required=True,
        tracking=True,
    )

    percentage_rate = fields.Float(string="Percentage (%)", min=0.0)

    percentage_base = fields.Char(string="Percentage Base")

    unit_price = fields.Monetary(string="Unit Price", min="0.0")
    uom_id = fields.Many2one('uom.uom', string= 'Unit of Measure')
    quantity = fields.Float(string="Quantity", min=0.0)
    estimated_amount = fields.Monetary('Estimated Amount', compute="_compute_estimated_amount", store=True)

    service_base = fields.Text(string='Service')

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
        default="transfer",
        string="Payment Terms",
        required=True,
        tracking=True,
        translate=True
    )

    payment_period = fields.Integer(
        string="Payment Period",
        required=True,
        tracking=True,
    )

    start_date = fields.Date(
        string = 'Start Date',
        default = lambda self: fields.Date.context_today(self) + timedelta(days=30),
        tracking=True, 
    )

    contract_period = fields.Integer(string="Period of the Contract", required=True, tracking=True)
    
    period_unit = fields.Selection(
        [
            ('Days', 'Days'),
            ('Months', 'Months'),
            ('Years', 'Years'),
        ], 
        default="Months",
        help='To add recurring interval of subscription contract',
        translate=True, required=True, tracking=True,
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
    
    refuse_reason_id = fields.Many2one('refuse.reason', string='Refuse Reason', tracking=True)


    def get_approval_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/contract/request/approve/{self.id}"

    def get_rejection_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/contract/request/reject/{self.id}"

    def get_request_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/web#id={self.id}&model={self._name}&view_type=form"
    

    def send_gm_approval_email(self):
        try:
            odoobot = self.env.ref('base.partner_root')
            dg_dep_id = int(self.env['ir.config_parameter'].sudo().get_param('clm.gm_department_id', 0))
            gm_mail = self.env['hr.department'].browse(dg_dep_id).manager_id.work_email if dg_dep_id else False
            email_values = {
                'email_from': odoobot.email,
                'email_to': gm_mail
            }
            template = self.env.ref('clm.email_template_contract_request', raise_if_not_found=False)
            if not template:
                _logger.error("Email template 'clm.email_template_contract_request' not found.")
                return
            
            template.sudo().send_mail(self.id, force_send=True, email_values=email_values)
        except Exception as e:
            _logger.error(f"Error occured while sending email: {e}")
        
    def _check_is_manager(self):
        """Check if the current user is the manager of the requesting department or their direct superior."""
        for rec in self:
            dep_manager = rec.department_id.manager_id
            current_employee = self.env.user.employee_id

            if not dep_manager:
                raise ValidationError(_("Validation failed. No manager is assigned to %s.") % rec.department_id.name)
            if current_employee == dep_manager:
                continue
            elif dep_manager.parent_id and dep_manager.parent_id == current_employee:
                continue
            else:
                raise ValidationError(_("Only the manager of the requesting department can confirm this request."))

    @api.depends('unit_price', 'quantity')
    def _compute_estimated_amount(self):
        for rec in self:
            if rec.unit_price and rec.quantity:
                rec.estimated_amount  = rec.unit_price * rec.quantity
    
    
    def _check_is_group_member(self, group_xml_id):
        group = self.env.ref(group_xml_id)
        if not self.env.user.has_group(group_xml_id):
            raise AccessError(_("Only members of the group %s can perform this action.") % group.name)

    def _group_expand_states(self, states, domain, order):
        return [key for key, val in type(self).state.selection]
    
    def _notify_legal_for_validation(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        state = 'structure'
        requests = self.search([('state', '=', state)])

        legal_users = self.env.ref('clm.group_legal_manager').users
        odoobot = self.env.ref('base.user_root', raise_if_not_found=False)
        
        if requests:
            for request in requests:
                template = self.env.ref('clm.email_template_contract_request_approval_state', raise_if_not_found=False)
                if template:
                    mail_values = {
                        'email_from': odoobot.email,
                        'email_to': ','.join([user.work_email for user in legal_users if user.work_email]),
                    }
                    try:
                        template.with_context(new_state_name=request.state).sudo().send_mail(request.id, force_send=True, email_values=mail_values)
                    except Exception as e:
                        _logger.error(f"Error notifying legal users for contract request {request.order_number}: {e}")
        else:
            _logger.info(f"No contract requests were found in state: {state}")
    
    def _notify_finance_for_validation(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        state = 'legal'
        requests = self.search([('state', '=', state)])

        finance_users = self.env.ref('clm.group_finance_manager').users
        odoobot = self.env.ref('base.user_root', raise_if_not_found=False)
        
        if requests:
            for request in requests:
                template = self.env.ref('clm.email_template_contract_request_approval_state', raise_if_not_found=False)
                if template:
                    mail_values = {
                        'email_from': odoobot.email,
                        'email_to': ','.join([user.work_email for user in finance_users if user.work_email]),
                    }
                    try:
                        template.with_context(new_state_name=request.state).sudo().send_mail(request.id, force_send=True, email_values=mail_values)
                    except Exception as e:
                        _logger.error(f"Error notifying finance users for contract request {request.order_number}: {e}")
        else:
            _logger.info(f"No contract requests were found in state: {state}")

    def _notify_general_manager_for_validation(self):
        state = 'finance'
        requests = self.search([('state', '=', state)])
        if requests:
            for request in requests:
                try:
                    request.send_gm_approval_email()
                except Exception as e:
                    _logger.error(
                        f"Error notifying the GM for contract request {request.order_number}: {e}"
                    )  
        else:
            _logger.info(f"No contract requests were found in state: {state}")
        
    
    def _notify_structure_manager(self):
        """Notify structure's manager by email when a contract request is created."""
        # base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        odoobot = self.env.ref('base.partner_root')

        for rec in self:
            template = self.env.ref('clm.email_template_contract_request_new', raise_if_not_found=False)
            manager = rec.department_id.manager_id
            if template:
                mail_values = {
                    'email_from': odoobot.email,
                    'email_to': manager.work_email
                }
                try:
                    template.sudo().send_mail(rec.id, force_send=True, email_values=mail_values)
                except Exception as e:
                    _logger.error(f"Error notifying {manager.name} for contract request {rec.order_number}: {e}")


    
    @api.model
    def create(self, vals):
        if vals.get('order_number', _('New')) == _('New'):
            vals['order_number'] = self.env['ir.sequence'].next_by_code('contract.request') or _('New')
        record = super(ContractRequest, self).create(vals)
        if record.state == 'draft':
            record._notify_structure_manager()

        return record


    def write(self, vals):
        if 'state' in vals:

            today = fields.Date.today()
            new_state = vals['state']

            allowed_transitions = {
                'draft': ['structure', 'approved'],
                'structure': ['legal', 'rejected'],
                'legal': ['finance', 'rejected'],
                'finance': ['approved', 'rejected'],
                'rejected': ['draft'],
                'approved': ['cancelled'],
                'cancelled': ['draft'],
            }
            
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            odoobot = self.env.ref('base.partner_root')

            for rec in self:
                current_state = rec.state

                if new_state not in allowed_transitions.get(current_state, []):
                    raise UserError(_("Transition from '%s' to '%s' is not allowed.") % (current_state, new_state))

                # transition specific logic
                if current_state == 'draft' and new_state == 'structure':
                    rec._check_is_manager()
                    rec.structure_sign_date = today
                    legal_users = self.env.ref('clm.group_legal_manager').sudo().users

                    template = self.env.ref('clm.email_template_contract_request_approval_state', raise_if_not_found=False)
                    if template:
                        mail_values = {
                            'email_from': odoobot.email,
                            'email_to': ','.join([user.work_email for user in legal_users if user.work_email]),
                        }
                        try:
                            template.with_context(new_state_name=new_state).sudo().send_mail(rec.id, force_send=True, email_values=mail_values)
                        except Exception as e:
                            _logger.error(f"Error notifying legal users for contract request {rec.order_number}: {e}")
                    for user in legal_users:
                        rec.activity_schedule(
                            'mail.mail_activity_data_todo', today, user_id=user.id,
                            summary=_("To approve/A approuver: %s") % rec.order_number,
                        )

                elif current_state == 'structure' and new_state == 'legal':
                    rec._check_is_group_member('clm.group_legal_manager')
                    rec.legal_sign_date = today

                    finance_users = self.env.ref('clm.group_finance_manager').sudo().users

                    template = self.env.ref('clm.email_template_contract_request_approval_state', raise_if_not_found=False)
                    if template:
                        mail_values = {
                            'email_from': odoobot.email,
                            'email_to': ','.join([user.work_email for user in finance_users if user.work_email]),
                        }
                        try:
                            template.with_context(new_state_name=new_state).sudo().send_mail(rec.id, force_send=True, email_values=mail_values)
                        except Exception as e:
                            _logger.error(f"Error notifying finance users for contract request {rec.order_number}: {e}")
                    for user in finance_users:
                        rec.activity_schedule(
                            'mail.mail_activity_data_todo', today, user_id=user.id,
                            summary=_("To approve/A approuver: %s") % rec.order_number,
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

                elif current_state == 'approved' and new_state == 'cancelled':
                    rec._check_is_group_member('clm.group_legal_manager')
                    

        return super(ContractRequest, self).write(vals)


    @api.constrains('order_number')
    def _check_unique_order_number(self):
        for record in self:
            if self.sudo().search([('order_number', '=', record.order_number), ('id', '!=', record.id)]):
                raise ValidationError(_("Order Number must be unique!"))
            
    @api.constrains('contract_amount')
    def _check_contract_amount(self):
        for rec in self:
            if rec.pricing_type == 'fixed' and rec.contract_amount <= 0.0:
                raise ValidationError(_("Contract Amount must be greater than 0."))
   
    @api.constrains('percentage_rate')
    def _check_percentage_rate(self):
        for rec in self:
            if rec.pricing_type == 'percentage' and rec.percentage_rate <= 0.0:
                raise ValidationError(_("Percentage rate must be greater than 0."))
   
    @api.constrains('unit_price')
    def _check_unit_price(self):
        for rec in self:
            if rec.pricing_type == 'unit' and rec.unit_price <= 0.0:
                raise ValidationError(_("Unit price rate must be greater than 0."))
        
    @api.constrains('payment_period')
    def _check_payment_period(self):
        for rec in self:
            if rec.payment_period <=0:
                raise ValidationError(_("Payment Period must be greater than 0."))
    
    @api.constrains('contract_period')
    def _check_contract_period(self):
        for rec in self:
            if rec.contract_period <= 0 :
                raise ValidationError(_("Contract Period must be greater than 0."))
    
    
    def action_request_draft(self):
        if self.refuse_reason_id:
            self.refuse_reason_id = False
        return self.write({'state': 'draft'})

    def action_request_structure(self):
        self.structure_sign_date = fields.Date.today()
        return self.write({'state': 'structure'})

    def action_request_legal(self):
        self.legal_sign_date = fields.Date.today()
        return self.write({'state': 'legal'})

    def action_request_finance(self):
        self.finance_sign_date = fields.Date.today()
        return self.write({'state': 'finance'})

    def action_request_approve(self):
        self.dg_sign_date = fields.Date.today()
        return self.write({'state': 'approved'})
    
    def action_approve_request_draft(self):
        if self.is_legacy:
            return self.write({'state': 'approved'})
        else:
            raise UserError(_('Only legacy document(s) could be activated from draft state.'))
    
    def action_request_reject_by_mail(self):
        return self.write({'state': 'rejected'})

    def action_request_reject(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Refuse Reason'),
            'res_model': 'legal.refuse.reason',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_request_id': self.id,
                'active_model': self._name 
                },
        }
    def action_view_contract(self):
        existing_contract = self.env['legal.contract'].search([('request_id', '=', self.id)], limit=1)
        
        if existing_contract:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Existing Contract',
                'res_model': 'legal.contract',
                'res_id': existing_contract.id,
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }
        else:
            raise MissingError(_('Contract has not been created yet.'))
        
    def action_create_contract(self):
        existing_contract = self.env['legal.contract'].search([('request_id', '=', self.id)], limit=1)
        
        if existing_contract:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Existing Contract',
                'res_model': 'legal.contract',
                'res_id': existing_contract.id,
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }
        context = {
            'default_request_id': self.id,
            'default_contract_title': self.contract_title,
            'default_contract_type': self.contract_type,
            'default_department_id': self.department_id.id,
            'default_requesting_user_id': self.user_id.id,
            'default_allowed_user_ids': [(6, 0, [self.user_id.id])],
            'default_partner_id': self.contracting_party_id.id,
            'default_currency_id': self.currency_id.id,
            'default_pricing_type': self.pricing_type,
            'default_unit_price': self.unit_price,
            'default_uom_id': self.uom_id.id,
            'default_quantity': self.quantity,
            'default_estimated_amount': self.estimated_amount,
            'default_percentage_rate': self.percentage_rate,
            'default_percentage_base': self.percentage_base,
            'default_service_base': self.service_base,
            # 'default_amount_ttc': self.amount_ttc,
            'default_contract_period': self.contract_period,
            'default_period_unit': self.period_unit,
            'default_payment_terms': self.payment_terms,
            'default_payment_period': self.payment_period,
            'default_state': 'draft',
            'default_is_legacy': self.is_legacy,
            'default_is_external': self.is_external,
            
        }
        _logger.info("Creating contract. Contract type: %s", self.contract_type)

        # Return an action to open the contract form view with the context
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Contract',
            'res_model': 'legal.contract',
            'view_mode': 'form',
            'view_type': 'form',
            'context': context,
            'target': 'current',
        }
    
    
class RefuseReason(models.Model):
    _name = "refuse.reason"
    _description = 'Refuse Reason of Legal Documents'

    name = fields.Char('Description', required=True, translate=True)
    active = fields.Boolean('Active', default=True)     