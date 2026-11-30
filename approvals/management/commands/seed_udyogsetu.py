from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import EnterpriseProfile, UserProfile
from approvals.models import CommonApplication, Department, DepartmentSubApplication, LicenseType
from compliance.models import ComplianceTask
from grievances.models import FeeReceipt, GrievanceTicket
from schemes.models import GovernmentScheme, SchemeApplication


class Command(BaseCommand):
    help = 'Seeds UdyogSetu with departments, license rules, schemes, and demo accounts.'

    def handle(self, *args, **options):
        depts_data = [
            ('SPCB', 'State Pollution Control Board', 'Consent to Establish (CTE) and Consent to Operate (CTO).'),
            ('FIRE', 'Fire & Emergency Services', 'Provisional and Final Fire Safety NOC.'),
            ('FACT', 'Directorate of Factories & Boilers', 'Factory building plan approval and registration.'),
            ('MUNI', 'Municipal Corporation', 'Industrial trade license and building occupancy.'),
            ('POWR', 'State Electricity Utility', 'High-tension / industrial power connection sanction.'),
            ('MSME', 'District Industries Centre (DIC)', 'Udyam support, subsidy verification, and incentives.'),
        ]
        depts = {}
        for code, name, desc in depts_data:
            d, _ = Department.objects.get_or_create(code=code, defaults={'name': name, 'description': desc})
            depts[code] = d

        licenses_data = [
            ('CTE-PCB', 'Consent to Establish (CTE)', 'SPCB', 'pre_establishment', 'all', 'green,orange,red', 0, 21, 5000, 365, 'Mandatory before plant construction for Green/Orange/Red industries.'),
            ('CTO-PCB', 'Consent to Operate (CTO)', 'SPCB', 'pre_operation', 'all', 'green,orange,red', 0, 21, 6500, 365, 'Required prior to starting commercial production.'),
            ('FIRE-NOC', 'Fire Safety NOC', 'FIRE', 'pre_operation', 'all', 'all', 0, 15, 2500, 365, 'Fire prevention and life-safety compliance certificate.'),
            ('FACT-REG', 'Factory License & Plan Approval', 'FACT', 'pre_establishment', 'manufacturing,food_processing,textiles,pharma_chem', 'all', 10, 20, 4000, 365, 'Required under Factories Act for units employing 10+ workers.'),
            ('TRADE-LIC', 'Municipal Trade & Establishment License', 'MUNI', 'pre_operation', 'all', 'all', 0, 7, 1500, 365, 'Annual local municipal trade registration.'),
            ('PWR-SAN', 'Industrial Power Load Sanction', 'POWR', 'pre_establishment', 'all', 'all', 0, 10, 3000, 730, 'Sanction for commercial/industrial electricity load.'),
            ('FSSAI-IND', 'Industrial Food Manufacturing License', 'MSME', 'pre_operation', 'food_processing', 'all', 0, 14, 3500, 365, 'Mandatory hygiene and manufacturing clearance for food units.'),
        ]
        licenses = {}
        for code, name, dcode, stage, secs, pols, min_w, sla, fee, freq, desc in licenses_data:
            lic, _ = LicenseType.objects.get_or_create(
                code=code,
                defaults={
                    'department': depts[dcode],
                    'name': name,
                    'stage': stage,
                    'applicable_sectors': secs,
                    'applicable_pollution': pols,
                    'min_workforce': min_w,
                    'sla_days': sla,
                    'statutory_fee': fee,
                    'compliance_frequency_days': freq,
                    'description': desc,
                },
            )
            licenses[code] = lic

        schemes_data = [
            ('PMEGP — Prime Minister Employment Generation Programme', 'Ministry of MSME', 'central', 'micro,small', 'all', 50.00, '15% to 35% margin money subsidy on project cost', 'Credit-linked subsidy program for setting up new micro enterprises in manufacturing and services.'),
            ('CGTMSE — Credit Guarantee Scheme', 'Ministry of MSME & SIDBI', 'central', 'micro,small', 'all', 500.00, 'Collateral-free credit guarantee up to Rs. 5 Crore', 'Facilitates collateral-free term loans and working capital for Micro and Small Enterprises.'),
            ('MSME Sustainable (ZED) Certification Scheme', 'Ministry of MSME', 'central', 'micro,small,medium', 'manufacturing,food_processing,textiles,pharma_chem', 2000.00, 'Up to 80% subsidy on Zero Defect Zero Effect certification', 'Financial support for adopting quality and eco-friendly manufacturing practices.'),
            ('State Capital Investment Subsidy for MSMEs', 'State Industries Department', 'state', 'micro,small,medium', 'manufacturing,food_processing,it_electronics', 1500.00, '25% capital subsidy on plant & machinery (up to Rs. 25 Lakhs)', 'Encourages new industrial investments and job creation across industrial focal points.'),
            ('Green Industrial Energy Efficiency Grant', 'State Energy & Industry Board', 'state', 'micro,small,medium,large', 'all', 5000.00, '30% reimbursement on solar & effluent treatment systems', 'Supports clean energy adoption and zero-liquid-discharge upgrades for factories.'),
        ]
        schemes = []
        for name, min_, lvl, cats, secs, max_inv, ben, desc in schemes_data:
            s, _ = GovernmentScheme.objects.get_or_create(
                name=name,
                defaults={
                    'ministry': min_,
                    'level': lvl,
                    'target_msme_categories': cats,
                    'target_sectors': secs,
                    'max_investment_lakhs': max_inv,
                    'benefit_summary': ben,
                    'description': desc,
                },
            )
            schemes.append(s)

        # Demo Users
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@udyogsetu.local', 'first_name': 'Portal', 'last_name': 'Admin', 'is_staff': True, 'is_superuser': True},
        )
        if created:
            admin_user.set_password('Admin@1234')
            admin_user.save()
        UserProfile.objects.get_or_create(user=admin_user, defaults={'role': 'admin', 'phone': '9876500000'})

        officer_user, created = User.objects.get_or_create(
            username='officer_spcb',
            defaults={'email': 'spcb.officer@udyogsetu.local', 'first_name': 'Rajesh', 'last_name': 'Sharma'},
        )
        if created:
            officer_user.set_password('Demo@1234')
            officer_user.save()
        UserProfile.objects.get_or_create(
            user=officer_user,
            defaults={'role': 'officer', 'department': depts['SPCB'], 'phone': '9876511111'},
        )

        applicant_user, created = User.objects.get_or_create(
            username='applicant1',
            defaults={'email': 'founder@shaktipack.in', 'first_name': 'Aarav', 'last_name': 'Mehta'},
        )
        if created:
            applicant_user.set_password('Demo@1234')
            applicant_user.save()
        UserProfile.objects.get_or_create(user=applicant_user, defaults={'role': 'applicant', 'phone': '9876522222'})

        ent, _ = EnterpriseProfile.objects.get_or_create(
            owner=applicant_user,
            enterprise_name='Shakti Eco Packaging Pvt Ltd',
            defaults={
                'entity_type': 'pvt_ltd',
                'msme_category': 'small',
                'pan_number': 'AABCS1234K',
                'gstin': '03AABCS1234K1Z5',
                'udyam_number': 'UDYAM-PB-09-0045120',
                'sector': 'manufacturing',
                'pollution_category': 'green',
                'investment_lakhs': 85.00,
                'workforce_count': 28,
                'land_area_sqm': 1200,
                'state': 'Punjab',
                'district': 'Jalandhar',
                'address': 'Plot 42, Focal Point Industrial Area, Jalandhar, Punjab',
            },
        )

        if not CommonApplication.objects.filter(applicant=applicant_user).exists():
            caf = CommonApplication.objects.create(
                applicant=applicant_user,
                enterprise=ent,
                project_title='Biodegradable Packaging Unit Expansion',
                project_investment_lakhs=85.00,
                site_address=ent.address,
                status='in_review',
                is_paid=True,
                declaration_accepted=True,
            )
            caf.selected_licenses.set([licenses['CTE-PCB'], licenses['FIRE-NOC'], licenses['FACT-REG']])
            caf.recalculate_total_fee()

            FeeReceipt.objects.create(caf=caf, paid_by=applicant_user, amount=caf.total_fee, payment_mode='upi')

            sub1 = DepartmentSubApplication.objects.create(
                caf=caf,
                department=depts['SPCB'],
                license_type=licenses['CTE-PCB'],
                status='under_review',
                sla_due_date=timezone.localdate() + timedelta(days=14),
                officer_remarks='Initial site coordinates verified; technical review in progress.',
            )
            sub2 = DepartmentSubApplication.objects.create(
                caf=caf,
                department=depts['FIRE'],
                license_type=licenses['FIRE-NOC'],
                status='approved',
                sla_due_date=timezone.localdate() + timedelta(days=10),
                reviewed_by=officer_user,
                officer_remarks='Hydrant layout approved.',
                approved_at=timezone.now(),
            )
            DepartmentSubApplication.objects.create(
                caf=caf,
                department=depts['FACT'],
                license_type=licenses['FACT-REG'],
                status='query_raised',
                sla_due_date=timezone.localdate() + timedelta(days=12),
                officer_remarks='Please clarify emergency exit width on east wing layout.',
            )

            ComplianceTask.objects.create(
                enterprise=ent,
                sub_application=sub2,
                title='Fire Safety NOC — Annual Renewal & Extinguisher Audit',
                authority=depts['FIRE'].name,
                frequency='annual',
                due_date=timezone.localdate() + timedelta(days=18),
                notes='Auto-scheduled upon Fire NOC approval.',
            )
            ComplianceTask.objects.create(
                enterprise=ent,
                title='Quarterly Ambient Air & Noise Self-Declaration',
                authority=depts['SPCB'].name,
                frequency='quarterly',
                due_date=timezone.localdate() - timedelta(days=3),
                notes='Pending upload of monitoring test sheet.',
            )

            SchemeApplication.objects.create(
                applicant=applicant_user,
                enterprise=ent,
                scheme=schemes[3],
                requested_amount_lakhs=21.25,
                bank_account_last4='4829',
                project_justification='25% capital subsidy request for automated thermoforming machinery.',
                status='under_review',
            )

            GrievanceTicket.objects.create(
                submitted_by=applicant_user,
                caf=caf,
                category='document_query',
                subject='Clarification format for factory east-wing layout',
                description='Requesting confirmation on whether PDF export of AutoCAD floor plan is acceptable.',
                status='open',
            )

        self.stdout.write(self.style.SUCCESS('UdyogSetu demo data seeded successfully!'))

