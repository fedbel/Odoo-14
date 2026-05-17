from odoo import _, api, fields, models

class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

    position_level = fields.Selection([
        ('1', '1'),
        ('2', '2'),
        ('3', '3')
    ], string='Level', default='1')

    direction_id = fields.Many2one(
        'hr.department', tracking=True)