# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.query_builder import Criterion
from frappe.utils import getdate


class LoanLead(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		address: DF.Link | None
		age: DF.Int
		amended_from: DF.Link | None
		applicant_name: DF.Data
		applicant_type: DF.Literal["Individual", "Business"]
		company_name: DF.Data | None
		contact: DF.Link | None
		date_of_birth: DF.Date | None
		email: DF.Data
		email_otp: DF.Password | None
		email_verification_status: DF.Literal["Pending", "Initiated", "Verified"]
		employment_type: DF.Literal["Salaried", "Self-employed"]
		income: DF.Currency
		lead_source: DF.Data | None
		loan_amount: DF.Currency
		loan_product: DF.Link
		mobile_number: DF.Phone
		mobile_verification_status: DF.Literal["Pending", "Initiated", "Verified"]
		pan: DF.Data | None
		proposed_tenure: DF.Int
		sms_otp: DF.Password | None
		status: DF.Data | None
	# end: auto-generated types

	def validate(self):
		if self.applicant_type == "Individual":
			self.age = getdate().year - getdate(self.date_of_birth).year


@frappe.whitelist()
def convert_to_loan_application(loan_lead: Document):
	frappe.has_permission("Loan Application", "create", throw=True)

	loan_application = frappe.new_doc("Loan Application")
	# Loan Application, like Loan, needs an existing Customer or Employee as applicant
	loan_application.applicant_type = "Customer"
	loan_application.applicant = get_or_create_customer(loan_lead)
	loan_application.applicant_email_address = loan_lead.email
	loan_application.applicant_name = loan_lead.applicant_name
	loan_application.applicant_phone_number = loan_lead.mobile_number
	loan_application.loan_product = loan_lead.loan_product
	loan_application.loan_amount = loan_lead.loan_amount
	loan_application.repayment_periods = loan_lead.proposed_tenure

	loan_application.save()


def get_or_create_customer(loan_lead: Document) -> str:
	"""Customer for a lead: one with the same email or mobile, else a new one linked to the lead's contact/address."""
	customer = frappe.qb.DocType("Customer")
	conditions = [customer.email_id == loan_lead.email]
	if loan_lead.mobile_number:
		conditions.append(customer.mobile_no == loan_lead.mobile_number)

	existing = frappe.qb.from_(customer).select(customer.name).where(Criterion.any(conditions)).limit(1).run()
	if existing:
		return existing[0][0]

	is_business = loan_lead.applicant_type == "Business"
	customer_doc = frappe.new_doc("Customer")
	customer_doc.customer_name = (is_business and loan_lead.company_name) or loan_lead.applicant_name
	customer_doc.customer_type = "Company" if is_business else "Individual"
	customer_doc.insert()

	for link_doctype, name in (("Contact", loan_lead.contact), ("Address", loan_lead.address)):
		if not name:
			continue
		doc = frappe.get_doc(link_doctype, name)
		doc.append("links", {"link_doctype": "Customer", "link_name": customer_doc.name})
		doc.save()

	customer_doc.customer_primary_contact = loan_lead.contact
	customer_doc.customer_primary_address = loan_lead.address
	customer_doc.save()

	return customer_doc.name
