# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models, fields, api, _
import requests
import pytz
import logging
from datetime import datetime


_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = "res.partner"

    """
    res.partner is used for personal data, regardless whether this is a customer, supplier, 
    company or a user.

    """
    
    
    representative_name = fields.Char(
        string="Representative Name",
    )
    

    commercial_register = fields.Char(
        string="Trade Register N°",
        tracking=True,
    )

    bank_ids = fields.One2many('res.partner.bank', 'partner_id', string='Banks')
    
    primary_bank_id = fields.Many2one(
        'res.partner.bank', 
        string='Default Bank', 
        domain="[('partner_id', '=', id)]", 
        tracking=True, 
        ondelete='cascade',
    )

    nis = fields.Char(
        string="NIS",
        tracking=True,
    )
    
    is_verified = fields.Boolean(
        string="Is Verified",
        help="True if all partner provided information are eligible",
        default=False,
    )

    company_status = fields.Char(
        string="Company Status",
    )

    contract_ids = fields.One2many(
        comodel_name="legal.contract",
        inverse_name="partner_id",
        string="Contracts",
    )

    feedback_ids = fields.One2many(
        'res.partner.feedback',
        'partner_id',
        string='Feedback'
    )
    
    feedback_count = fields.Integer(
        string='Feedback Count',
        compute='_compute_feedback_count'
    )

    permit_no = fields.Char('Permit No', tracking=True)

    
    @api.depends('feedback_ids')
    def _compute_feedback_count(self):
        for partner in self:
            partner.feedback_count = len(partner.feedback_ids)

    # def action_view_partner_feedback(self):
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Partner Feedback',
    #         'res_model': 'res.partner.feedback',
    #         'view_mode': 'tree,form',
    #         'domain': [('partner_id', '=', self.id)],
    #         'context': {'default_partner_id': self.id},
    #     }

    @api.model
    def get_last_sync_time(self):
        return self.env["ir.config_parameter"].sudo().get_param("clm.last_sync_time", default="2010-01-01 00:00:00")

    @api.model
    def set_last_sync_time(self, timestamp):
        self.env["ir.config_parameter"].sudo().set_param("clm.last_sync_time", timestamp)

    # @api.model
    def action_sync_providers(self):
        
        url = "http://10.33.0.40:8081/api/web-receipt-from-supplier/order-partner"
        headers = {
            "x-auth-token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VybmFtZSI6Ik90bWFuZS5CZW5tb3Vzc2EiLCJwYXNzd29yZCI6IjE5OTUiLCJpYXQiOjE3MzkxOTM4NzR9.xiC-smnmJ3dGx2491wG52HH2ROR1dFZd-votoY_D850",
        }
        
        last_sync_time_str = self.get_last_sync_time()
        last_sync_time = datetime.strptime(last_sync_time_str, "%Y-%m-%d %H:%M:%S")
        _logger.info("Last sync time: %s", last_sync_time)
        
        category = self.env['res.partner.category'].search([('name', '=', 'Partner')], limit=1)
        if not category:
            category = self.env['res.partner.category'].create({'name': 'Partner'})
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            providers = response.json().get("orderPartner", [])

            if not providers:
                _logger.info("No new providers found.")
                return

            existing_partners = self.env["res.partner"].search_read(
                [("category_id", "=", category.id)],
                ["id", "name", "vat", "street", "write_date"]
            )

            _logger.info(f"Total existing partners found: {len(existing_partners)}")

            existing_dict = {
                p["name"]: p for p in existing_partners
            }

            to_create = []
            to_update = []
            new_sync_time = datetime.now(pytz.timezone('CET')).strftime("%Y-%m-%d %H:%M:%S")
            
            for provider in providers:
                name = provider.get("LEGALNAME1")
                if not name:
                    _logger.warning(f"Skipping provider {provider.get('CUSTOMERSUPPLIERCODE')} due to missing name.")
                    continue
                
                # key = (partner_vals['name'], partner_vals['vat'])

                # creation_datetime = provider.get("CREATIONDATETIME")
                if name in existing_dict:
                    last_update_str = provider.get("LASTUPDATEDATETIME")
                    if last_update_str: 
                        last_update_datetime = datetime.strptime(last_update_str.split(".")[0], "%Y-%m-%d %H:%M:%S")
                        if last_update_datetime > last_sync_time:
                            
                            country_code = provider.get("COUNTRYCODE")
                            country = self.env['res.country'].search([('code', '=', country_code)], limit=1)
                            
                            partner_vals = {
                                'vat' : provider.get("FISCALCODE"),
                                'commercial_register' : provider.get("TAXREGISTRATIONNUMBER"),
                                'street' : provider.get("ADDRESSLINE1"),
                                'city' : provider.get("TOWN"),
                                'country_id' : country.id if country else False,
                                'phone' : provider.get("PHONENUMBER"),
                                'email' : provider.get("EMAILADDRESS"),
                                'representative_name' : provider.get("PERSON"),
                                'function' : provider.get("ROLEINTHECOMPANY"),
                                # 'category_id': [(6, 0, [category.id])], 
                                # 'nis': provider.get(""),
                                # 'bank' : provider.get(""), 
                                # 'bank_agency_code' : provider.get(""),
                                # 'bank_acc_num' : provider.get(""),
                                }
                            existing_partner = existing_dict[name]
                            to_update.append((existing_partner["id"], partner_vals))
                else:
                    country_code = provider.get("COUNTRYCODE")
                    country = self.env['res.country'].search([('code', '=', country_code)], limit=1)
                    partner_vals = {
                        'company_type': 'company',
                        'name' : name,
                        'vat' : provider.get("FISCALCODE"),
                        'commercial_register' : provider.get("TAXREGISTRATIONNUMBER"),
                        'street' : provider.get("ADDRESSLINE1"),
                        'city' : provider.get("TOWN"),
                        'country_id' : country.id if country else False,
                        'phone' : provider.get("PHONENUMBER"),
                        'email' : provider.get("EMAILADDRESS"),
                        'representative_name' : provider.get("PERSON"),
                        'function' : provider.get("ROLEINTHECOMPANY"),
                        'category_id': [(6, 0, [category.id])], 
                        # 'nis': provider.get(""),
                        # 'bank' : provider.get(""), 
                        # 'bank_agency_code' : provider.get(""),
                        # 'bank_acc_num' : provider.get(""),
                        }
                    to_create.append(partner_vals)

            if to_create:
                self.env["res.partner"].create(to_create)
                _logger.info(f"Inserted {len(to_create)} new providers.")

            if to_update:
                for partner_id, vals in to_update:
                    self.env["res.partner"].browse(partner_id).write(vals)
                _logger.info(f"Updated {len(to_update)} existing providers.")

            self.set_last_sync_time(new_sync_time)
            _logger.info(f"Ending sync process.")

        except requests.exceptions.RequestException as e:
            _logger.error("Error syncing providers: %s", e)
                