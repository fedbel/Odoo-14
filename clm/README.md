# Contract Lifecycle Management (CLM) System

A comprehensive Odoo-based contract management platform designed to centralize, automate, and streamline contract processes across organizations.
# Disclaimer

This project is a sanitized and simplified demonstration version of a Contract Lifecycle Management (CLM) solution.
All sensitive information, confidential documents, and proprietary identifiers have been removed or anonymized.

## 🎯 Project Objectives

- **Centralize** contract management processes in a single, unified platform
- **Automate** approval workflows to reduce manual intervention
- **Improve** contract traceability and visibility across departments
- **Ensure** compliance with internal procedures and regulatory requirements
- **Reduce** processing delays and eliminate redundant manual operations
- **Facilitate** seamless coordination between departments
- **Provide** comprehensive reporting and monitoring capabilities

## Key Features

### Contract Request Management
- Creation and submission of contract requests through a standardized interface
- Multi-stage draft and validation workflow
- Automatic contract numbering system for easy tracking and reference

### Multi-Level Approval Workflow
Structured approval process involving:
- **Structure Manager** – Initial contract structure validation
- **Legal Department** – Compliance and legal review
- **Finance Department** – Budget and financial impact assessment
- **General Management** – Final authorization and approval

### Contract Tracking
- Real-time contract status monitoring
- Automatic start and end date tracking
- Renewal and expiration date management with alerts
- Proactive notifications for upcoming events

### Amendment Management
- Creation and tracking of contract amendments
- Financial impact tracking for amendments
- Complete amendment history and audit trail

### Document Management
- Centralized attachment handling
- Version tracking for all documents
- Unified document repository with access control

## Workflow Overview

```
Contract Request 
    ↓
Manager Validation 
    ↓
Legal Validation 
    ↓
Finance Validation 
    ↓
General Management Approval 
    ↓
Contract Activation 
    ↓
Monitoring / Amendments / Renewal 
    ↓
Closure or Expiration
```

## Technical Stack

### Backend
- **Odoo** – ERP framework and application server
- **Python** – Core business logic and backend processing
- **PostgreSQL** – Reliable relational database

### Frontend
- **XML/QWeb** – Odoo view templates and UI markup

### Tools & Environment
- **Git** – Version control and collaboration
- **Docker** – Containerization and deployment
- **Linux** – Server operating system

## Architecture

The project follows Odoo's modular architecture principles:

- **Custom Business Models** – Domain-specific data structures for contract management
- **Automated Workflows** – State machines and business logic automation
- **Security Groups & Access Rights** – Fine-grained role-based access control
- **Scheduled Actions** – Cron jobs for automated processes (reminders, expirations)
- **Dynamic Reports** – Configurable reporting and analytics
- **Email Notifications** – Automated communication for workflow events

## Security & Access Management

The system implements comprehensive role-based access control (RBAC) to ensure secure handling of sensitive contract data:

| Role | Capabilities |
|------|--------------|
| **Requester** | Create contract requests, track status, view own submissions |
| **Legal Team** | Review compliance, validate contract terms, approve/reject |
| **Finance Team** | Validate budgets, assess financial impact, approve spending |
| **Management** | Final authorization, strategic oversight, policy enforcement |
| **Administrator** | System configuration, access control, data management |

## Project Outcomes

The implementation has delivered significant organizational improvements:

✅ **Improved processing efficiency** – Streamlined workflows reduce time-to-approval  
✅ **Reduced approval delays** – Parallel and sequential workflows optimize scheduling  
✅ **Better contract visibility** – Centralized repository provides single source of truth  
✅ **Enhanced compliance monitoring** – Automated validation ensures policy adherence  
✅ **Centralized contract repository** – All contracts accessible in one secure location  
✅ **Improved department collaboration** – Transparent workflows enable better coordination

## Installation & Setup

### Prerequisites
- Odoo 14 instance
- PostgreSQL database
- Python 3.8+

## Dependencies 
- hr
- mail
- contacts
- uom

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <https://github.com/fedbel/Odoo-14.git>
   cd clm
   ```

2. **Install the module**
   - Add the module folder to your `custom-addons` directory
   - Restart the Odoo server
   - Navigate to Apps menu in Odoo
   - Update the Apps list
   - Search for "Contract Lifecycle Management"
   - Click Install

4. **Configure access groups**
   - Set up security groups in Settings → Users & Companies
   - Assign users to appropriate roles

## Usage

### Creating a Contract Request
1. Navigate to **Contract Request** → **Create**
2. Fill in required contract details
3. Attach relevant documents
4. Submit for approval

### Tracking Status
- View all contracts in the **Contract Dashboard**
- Monitor approval progress in real-time
- Set up alerts for expiration dates

### Managing Amendments
1. Open the contract from the Contract menu
2. Click **Request Amendment**
3. Document changes and financial impact
4. Submit for approval following the same workflow

## Future Enhancements

- **Electronic Signature Integration** – Digital signing for faster approvals
- **OCR/Document Scanning** – Automated text extraction from scanned documents
- **Advanced Analytics Dashboards** – ML-powered insights and predictions
- **Vendor Portal Integration** – Direct vendor access for contract management
- **Automated SLA Monitoring** – Real-time compliance tracking against Service Level Agreements

## License

This project is licensed under the GNU General Public License v3.0 (GPL-3.0).

---

**Last Updated:** 05/2026
**Maintained by:** [F. BELARBI]