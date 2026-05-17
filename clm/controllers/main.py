from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError, AccessError
import logging

_logger = logging.getLogger(__name__)

class ContractRequestController(http.Controller):

    @http.route('/contract/request/approve/<int:request_id>', type='http', auth="user", website=True)
    def approve_request(self, request_id, **kwargs):
        try:
            contract_request = request.env['contract.request'].sudo().browse(request_id)
            
            if not contract_request.exists():
                return request.render('clm.contract_request_approve_error_template')
                            
            if contract_request.state == 'finance':
                contract_request.action_request_approve()
                # return request.render('clm.contract_request_approval_success_page')
                return request.redirect('/web#id=%d&view_type=form&model=contract.request' % contract_request.id)
            
            elif contract_request.state == 'approved':
                return request.render('clm.request_already_approved_page')

            elif contract_request.state == 'rejected':
                return request.render('clm.request_already_rejected_page')
            
        except AccessError as e:
            _logger.exception("An access error occurred: %s", e)
            return request.render('clm.access_denied_page')
        
        except ValidationError as e:
            _logger.exception("A validation error occurred: %s", e)
            return request.render('clm.validation_error_page')          
        
        except Exception as e :
            _logger.exception("An unexpected error occurred: %s", e)
            return request.render('clm.exception_page')
            

    @http.route('/contract/request/reject/<int:request_id>', type='http', auth="user", website=True)
    def reject_request(self, request_id, **kwargs):
        try:
            contract_request = request.env['contract.request'].sudo().browse(request_id)
            
            if not contract_request:
                return request.render('clm.contract_request_reject_error_template')
                
            if contract_request.state == 'finance':
                contract_request.action_request_reject_by_mail()
                # return request.render('clm.contract_request_rejection_success_page')
                return request.redirect('/web#id=%d&view_type=form&model=contract.request' % contract_request.id)
            
            elif contract_request.state == 'approved':
                return request.render('clm.request_already_approved_page')

            elif contract_request.state == 'rejected':
                return request.render('clm.request_already_rejected_page')
            
        except AccessError as e:
            _logger.exception("An access error occurred: %s", e)
            return request.render('clm.access_denied_page')
        
        except ValidationError as e:
            _logger.exception("A validation error occurred: %s", e)
            return request.render('clm.validation_error_page')          
        
        except Exception as e :
            _logger.exception("An unexpected error occurred: %s", e)
            return request.render('clm.exception_page')

    # amendment 
    
    @http.route('/amendment/request/approve/<int:request_id>', type='http', auth="user", website=True)
    def approve_amendment_request(self, request_id, **kwargs):
        try:
            amendment_request = request.env['amendment.request'].sudo().browse(request_id)
            
            if not amendment_request :
                return request.render('clm.amendment_request_approve_error_template')
                
            if amendment_request.state == 'finance':
                amendment_request.action_amendment_request_approve()
                # return request.render('clm.amendment_approval_success_page')
                return request.redirect('/web#id=%d&view_type=form&model=amendment.request' % amendment_request.id)
            
            elif amendment_request.state == 'approved':
                return request.render('clm.request_already_approved_page')

            elif amendment_request.state == 'rejected':
                return request.render('clm.request_already_rejected_page')
        
        except AccessError as e:
            _logger.exception("An access error occurred: %s", e)
            return request.render('clm.access_denied_page')
        
        except ValidationError as e:
            _logger.exception("A validation error occurred: %s", e)
            return request.render('clm.validation_error_page')          
        
        except Exception as e :
            _logger.exception("An unexpected error occurred: %s", e)
            return request.render('clm.exception_page')

                
    
    
    @http.route('/amendment/request/reject/<int:request_id>', type='http', auth="user", website=True)
    def reject_amendment_request(self, request_id, **kwargs):
        
        try:
            amendment_request = request.env['amendment.request'].sudo().browse(request_id)
            
            if not amendment_request :
                return request.render('clm.amendment_request_reject_error_template')
            
            if amendment_request.state == 'finance':
                amendment_request.action_request_reject_by_mail()
                # return request.render('clm.amendment_rejection_success_page')
                return request.redirect('/web#id=%d&view_type=form&model=amendment.request' % amendment_request.id)
            
            elif amendment_request.state == 'approved':
                return request.render('clm.request_already_approved_page')

            
            elif amendment_request.state == 'rejected':
                return request.render('clm.request_already_rejected_page')
            
        
        except AccessError as e:
            _logger.exception("An access error occurred: %s", e)
            return request.render('clm.access_denied_page')
        
        except ValidationError as e:
            _logger.exception("A validation error occurred: %s", e)
            return request.render('clm.validation_error_page')          
        
        except Exception as e :
            _logger.exception("An unexpected error occurred: %s", e)
            return request.render('clm.exception_page')