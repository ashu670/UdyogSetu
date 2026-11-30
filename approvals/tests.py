from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import EnterpriseProfile, UserProfile
from approvals.models import CommonApplication, Department, DepartmentSubApplication, LicenseType
from compliance.models import ComplianceTask
from grievances.models import DocumentItem, FeeReceipt, GrievanceTicket
from schemes.models import GovernmentScheme, SchemeApplication


class UdyogSetuFullCrudTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(code='SPCB', name='Pollution Board')
        self.lic = LicenseType.objects.create(
            department=self.dept,
            name='Consent to Establish',
            code='CTE-1',
            sla_days=15,
            statutory_fee=2000,
            compliance_frequency_days=180,
        )
        self.scheme = GovernmentScheme.objects.create(
            name='MSME Capital Subsidy',
            ministry='Ministry of MSME',
            level='central',
            target_msme_categories='micro,small',
            target_sectors='all',
            max_investment_lakhs=500,
            benefit_summary='25% subsidy',
            description='Test scheme',
        )

        self.applicant = User.objects.create_user(username='app1', password='Password@1')
        UserProfile.objects.create(user=self.applicant, role='applicant')

        self.officer = User.objects.create_user(username='off1', password='Password@1')
        UserProfile.objects.create(user=self.officer, role='officer', department=self.dept)

        self.admin = User.objects.create_superuser(username='adm1', email='a@b.com', password='Password@1')
        UserProfile.objects.create(user=self.admin, role='admin')

    def test_enterprise_crud_flow(self):
        self.client.login(username='app1', password='Password@1')
        # Create
        resp = self.client.post(reverse('accounts:enterprise_create'), {
            'enterprise_name': 'Alpha Textiles',
            'entity_type': 'pvt_ltd',
            'msme_category': 'small',
            'pan_number': 'abcde1234f',
            'gstin': '',
            'udyam_number': '',
            'sector': 'textiles',
            'pollution_category': 'green',
            'investment_lakhs': '45.00',
            'workforce_count': 20,
            'land_area_sqm': 600,
            'state': 'Punjab',
            'district': 'Ludhiana',
            'address': 'Plot 10, Ludhiana',
        })
        self.assertEqual(resp.status_code, 302)
        ent = EnterpriseProfile.objects.get(enterprise_name='Alpha Textiles')
        self.assertEqual(ent.pan_number, 'ABCDE1234F')

        # Read
        self.assertEqual(self.client.get(reverse('accounts:enterprise_detail', args=[ent.pk])).status_code, 200)

        # Update
        resp = self.client.post(reverse('accounts:enterprise_edit', args=[ent.pk]), {
            'enterprise_name': 'Alpha Textiles Updated',
            'entity_type': 'pvt_ltd',
            'msme_category': 'small',
            'pan_number': 'ABCDE1234F',
            'gstin': '',
            'udyam_number': '',
            'sector': 'textiles',
            'pollution_category': 'green',
            'investment_lakhs': '50.00',
            'workforce_count': 25,
            'land_area_sqm': 600,
            'state': 'Punjab',
            'district': 'Ludhiana',
            'address': 'Plot 10, Ludhiana',
        })
        self.assertEqual(resp.status_code, 302)
        ent.refresh_from_db()
        self.assertEqual(ent.enterprise_name, 'Alpha Textiles Updated')

        # Delete
        resp = self.client.post(reverse('accounts:enterprise_delete', args=[ent.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(EnterpriseProfile.objects.filter(pk=ent.pk).exists())

    def test_caf_routing_officer_approval_auto_compliance_and_fee_receipt(self):
        ent = EnterpriseProfile.objects.create(
            owner=self.applicant,
            enterprise_name='Beta Foods',
            pan_number='AABCB1234C',
            district='Amritsar',
            address='Industrial Area, Amritsar',
        )
        self.client.login(username='app1', password='Password@1')

        # Upload Vault Document
        doc_file = SimpleUploadedFile('layout.pdf', b'%PDF-1.4 sample', content_type='application/pdf')
        self.assertEqual(
            self.client.post(reverse('grievances:doc_create'), {
                'enterprise': ent.pk,
                'title': 'Plant Layout',
                'doc_type': 'site_plan',
                'file': doc_file,
            }).status_code,
            302,
        )
        doc = DocumentItem.objects.get(title='Plant Layout')

        # Create CAF & route
        resp = self.client.post(reverse('approvals:caf_create'), {
            'enterprise': ent.pk,
            'project_title': 'Cold Storage Plant',
            'project_investment_lakhs': '40.00',
            'site_address': 'Plot 5, Amritsar',
            'selected_licenses': [self.lic.pk],
            'supporting_documents': [doc.pk],
            'declaration_accepted': True,
            'action': 'submit',
        })
        self.assertEqual(resp.status_code, 302)
        caf = CommonApplication.objects.get(project_title='Cold Storage Plant')
        self.assertEqual(caf.total_fee, 2000)
        self.assertEqual(caf.sub_applications.count(), 1)
        sub = caf.sub_applications.first()

        # Fee payment -> FeeReceipt
        self.assertEqual(
            self.client.post(reverse('grievances:caf_pay', args=[caf.pk]), {'payment_mode': 'upi'}).status_code,
            302,
        )
        caf.refresh_from_db()
        self.assertTrue(caf.is_paid)
        self.assertTrue(FeeReceipt.objects.filter(caf=caf).exists())

        # Officer approves -> auto-schedules ComplianceTask
        self.client.login(username='off1', password='Password@1')
        resp = self.client.post(reverse('approvals:officer_review', args=[sub.pk]), {
            'status': 'approved',
            'officer_remarks': 'All parameters verified.',
        })
        self.assertEqual(resp.status_code, 302)
        sub.refresh_from_db()
        caf.refresh_from_db()
        self.assertEqual(sub.status, 'approved')
        self.assertEqual(caf.status, 'completed')
        self.assertEqual(ComplianceTask.objects.filter(enterprise=ent, sub_application=sub).count(), 1)

        # Applicant opens NOC Certificate & completes ComplianceTask
        self.client.login(username='app1', password='Password@1')
        self.assertEqual(self.client.get(reverse('approvals:noc_certificate', args=[sub.pk])).status_code, 200)
        task = ComplianceTask.objects.get(enterprise=ent)
        self.assertEqual(self.client.post(reverse('compliance:complete', args=[task.pk])).status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.status, 'completed')

    def test_scheme_and_grievance_crud(self):
        ent = EnterpriseProfile.objects.create(
            owner=self.applicant,
            enterprise_name='Gamma Tech',
            msme_category='micro',
            pan_number='AABCG1234D',
            district='Mohali',
            address='IT Park, Mohali',
            investment_lakhs=20,
        )
        self.client.login(username='app1', password='Password@1')

        # Scheme Apply + Edit
        self.assertEqual(
            self.client.post(reverse('schemes:apply'), {
                'enterprise': ent.pk,
                'scheme': self.scheme.pk,
                'requested_amount_lakhs': '5.00',
                'bank_account_last4': '9988',
                'project_justification': 'Need capital subsidy.',
            }).status_code,
            302,
        )
        sapp = SchemeApplication.objects.get(enterprise=ent)
        self.assertEqual(
            self.client.post(reverse('schemes:app_edit', args=[sapp.pk]), {
                'enterprise': ent.pk,
                'scheme': self.scheme.pk,
                'requested_amount_lakhs': '6.00',
                'bank_account_last4': '9988',
                'project_justification': 'Updated subsidy request.',
            }).status_code,
            302,
        )
        sapp.refresh_from_db()
        self.assertEqual(float(sapp.requested_amount_lakhs), 6.0)

        # Grievance Create + Admin Resolve
        self.assertEqual(
            self.client.post(reverse('grievances:ticket_create'), {
                'category': 'sla_delay',
                'subject': 'Need SLA update',
                'description': 'Checking application review progress.',
            }).status_code,
            302,
        )
        ticket = GrievanceTicket.objects.get(submitted_by=self.applicant)
        self.client.login(username='adm1', password='Password@1')
        self.assertEqual(
            self.client.post(reverse('grievances:ticket_resolve', args=[ticket.pk]), {
                'status': 'resolved',
                'resolution_note': 'Officer assigned.',
            }).status_code,
            302,
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, 'resolved')

    def test_wizard_and_public_pages(self):
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schemes:finder')).status_code, 200)
        resp = self.client.post(reverse('approvals:wizard'), {
            'sector': 'manufacturing',
            'pollution_category': 'green',
            'workforce_count': 12,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Consent to Establish')
