from django.core.management.base import BaseCommand
from logistics.models import LogisticsPartner

class Command(BaseCommand):
    help = 'Set up initial logistics data'

    def handle(self, *args, **options):
        self.stdout.write('Setting up logistics data...')
        
        # Create logistics partner (Amazon)
        logistics_partner, created = LogisticsPartner.objects.get_or_create(
            name="Amazon",
            defaults={
                'contact_email': "logistics@amazon.in",
                'contact_phone': "1800-3000-9009",
                'is_active': True
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created logistics partner: {logistics_partner.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'Logistics partner already exists: {logistics_partner.name}'))

        self.stdout.write(self.style.SUCCESS('Logistics setup completed successfully!'))
