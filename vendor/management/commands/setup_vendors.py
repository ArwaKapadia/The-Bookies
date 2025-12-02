from django.core.management.base import BaseCommand
from vendor.models import VendorStore, Vendor, Brand
from store.models import Product

class Command(BaseCommand):
    help = 'Set up initial vendor data'

    def handle(self, *args, **options):
        self.stdout.write('Setting up vendor data...')
        
        # Create main vendor store
        vendor_store, created = VendorStore.objects.get_or_create(
            name="The Bookies",
            defaults={
                'address': "TCET, A-Block, Gate No 5, Thakur Educational Campus, Thakur Rd, Thakur Village, Kandivali East, Mumbai, Maharashtra 400101",
                'contact_phone': "022-12345678",
                'contact_email': "info@thebookies.com"
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created vendor store: {vendor_store.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'Vendor store already exists: {vendor_store.name}'))

        # Create brand
        brand, created = Brand.objects.get_or_create(
            name="The Bookies",
            defaults={
                'description': "Premium book supplier across India"
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created brand: {brand.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'Brand already exists: {brand.name}'))

        # Create vendors
        vendors_data = [
            {
                'name': 'Rohit Kapoor',
                'contact_no': '7738005466',
                'gst_no': '95684673652949',
                'address': 'Qutbi Manzil, Marol, Church Road, Andheri east, mumbai - 400059',
                'state': 'MAHARASHTRA',
                'email': 'rohit.kapoor@thebookies.com'
            },
            {
                'name': 'Aman Gupta',
                'contact_no': '9856471265',
                'gst_no': '948756194568276',
                'address': 'Ahmedabad, Gujarat - 380001',
                'state': 'GUJARAT',
                'email': 'aman.gupta@thebookies.com'
            },
            {
                'name': 'Sushruth Singh',
                'contact_no': '8569743215',
                'gst_no': '845697325416849',
                'address': 'Chandigarh, Punjab - 160001',
                'state': 'PUNJAB',
                'email': 'sushruth.singh@thebookies.com'
            },
            {
                'name': 'Siddhart Singhania',
                'contact_no': '9819635671',
                'gst_no': '875469325915654',
                'address': 'Jaipur, Rajasthan - 302001',
                'state': 'RAJASTHAN',
                'email': 'siddhart.singhania@thebookies.com'
            }
        ]

        for vendor_data in vendors_data:
            vendor, created = Vendor.objects.get_or_create(
                gst_no=vendor_data['gst_no'],
                defaults=vendor_data
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created vendor: {vendor.name} - {vendor.state}'))
            else:
                self.stdout.write(self.style.WARNING(f'Vendor already exists: {vendor.name}'))

        # Assign all products to all vendors (they can supply all products in their states)
        products = Product.objects.all()
        vendors = Vendor.objects.all()
        
        for vendor in vendors:
            for product in products:
                vendor_product, created = vendor.products.get_or_create(
                    product=product,
                    defaults={'is_available': True}
                )
                
                if created:
                    self.stdout.write(f'Assigned {product.title} to {vendor.name}')

        self.stdout.write(self.style.SUCCESS('Vendor setup completed successfully!'))
