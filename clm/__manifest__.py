# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "Contract Lifecycle Management",
    "version": "14.0.2",
    "category": "Contract Management",
    "license": "AGPL-3",
    "author": "F.BELARBI",
    "installable": True,
    "application": True,
    "summary": '''
        Framework Contracts between company and customers, company and vendors.
    ''',
    "description":'''
        -Contract request and creation.
        -Creating contracts using pre-defined templates and legal clauses.
        -Amendment request and creation.
        -Manage approval workflow.
        -Manage partners/suppliers information
    ''',
    "depends": ["base","mail", "contacts", "hr", "uom"],
    "data": [    
        "security/security.xml",
        "security/ir.model.access.csv",

        "data/data.xml",
        "data/request_email.xml",

        "views/res_config_settings_views.xml",
        "views/template_version_view.xml",
        "views/contract_template_view.xml",
        "views/controller_template.xml",
        "views/contract_amendment_view.xml",
        "views/contract_version_view.xml",
        "views/contract_amendment_request_view.xml",
        "views/contract_review_view.xml",
        "views/contract_view.xml",
        "views/res_partner_feedback.xml",
        "views/res_partner_view.xml",
        "views/contract_request_view.xml",
        "views/refuse_reason_view.xml",
        "views/contract_reports.xml",
        
        
        "report/contract_report.xml",
        "report/amendment_report.xml",
        # "report/amendment_report_manual.xml",
        "report/contract_request_report.xml",
        "report/contractual_monitoring_report.xml",
        "report/amendment_request_report.xml",

        "wizard/legal_refuse_reason.xml",
    ],
    
    "images": ['static/description/icon.png'],
}
