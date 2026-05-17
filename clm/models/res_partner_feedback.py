from odoo import models, fields, api

class ResPartnerFeedback(models.Model):
    _name = 'res.partner.feedback'
    _description = 'Partner Feedback'
    _rec_name = 'partner_id'

    partner_id = fields.Many2one(
        'res.partner',
        string='Partner',
        required=True,
        ondelete='cascade'
    )

    contract_id = fields.Many2one(
        'legal.contract',
        string='Contract',
        domain="[('partner_id', '=', partner_id)]"
    )

    amendment_id = fields.Many2one(
        'legal.contract.amendment',
        string='Amendment',
        domain="[('contract_id', '=', contract_id), ('partner_id', '=', partner_id)]"
    )


    date = fields.Date(
        string='Date',
        default=fields.Date.context_today,
        required=True
    )

    user_id = fields.Many2one(
        'res.users',
        string='Given by',
        default=lambda self: self.env.user,
        required=True
    )

    reliability = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent')
    ], string='Reliability')

    communication = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent')
    ], string='Communication')

    quality = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent')
    ], string='Quality')

    responsiveness = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent')
    ], string='Responsiveness')

    comment = fields.Text(string='Additional Comments')

    average_score = fields.Float(
        string='Average Score',
        compute='_compute_average_score',
        store=True
    )

    @api.depends('reliability', 'communication', 'quality', 'responsiveness')
    def _compute_average_score(self):
        for record in self:
            scores = [
                int(record.reliability) if record.reliability else 0,
                int(record.communication) if record.communication else 0,
                int(record.quality) if record.quality else 0,
                int(record.responsiveness) if record.responsiveness else 0,
            ]
            valid_scores = [s for s in scores if s > 0]
            record.average_score = sum(valid_scores) / len(valid_scores) if valid_scores else 0