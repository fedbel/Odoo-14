from odoo import api, fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    gm_department_id = fields.Many2one(
        'hr.department', 
        string="General Management Department",
        config_parameter="clm.gm_department_id",
        help="Select the department functioning as General Management."
    )
    
    legal_department_id = fields.Many2one(
        'hr.department', 
        string="Legal Department",
        config_parameter="clm.legal_department_id",
        help="Select the department functioning as the Legal department."
    )
