from odoo import models, fields, api, _
from odoo.tools import date_utils
from odoo.exceptions import ValidationError, UserError
from num2words import num2words
from random import randint
import logging
from datetime import timedelta
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)

class LegalContractReview(models.Model):  
    _inherit = ['mail.thread', 'mail.activity.mixin'] 
    _name = 'legal.contract.review'
    _description = 'Legal Contract Review'
    _order = "id desc"
    
    active = fields.Boolean('Active', default=True)

    contract_id = fields.Many2one(
        'legal.contract', 
        string="Legal Contract", 
        ondelete="cascade",
        required=True,
        readonly=True,
    )

    user_id = fields.Many2one(
        comodel_name="res.users",
        string="User",
        index=True,
        default=lambda self: self.env.user,
        tracking=True
        )
    

    contract_review = fields.Selection(
         [
            ('approve', 'Approve'),
            ('change', 'Request Change'),

        ], 
        tracking=True,
        required=True,
        string="Review"
    )

    requested_change = fields.Text("Requested Change", tracking=True)

    
