from django.core.management.base import BaseCommand
from warehouse.models import Warehouse, StorageLocation, WarehouseInventory
from store.models import Product

class Command(BaseCommand):
    help = 'Set up initial warehouse data'

    def handle(self, *args, **options):
        self.stdout.write('Setting up warehouse data...')

        # Create warehouses
        warehouses_data = [
            {
                'name': 'Central Warehouse (Maharashtra)',
                'address': 'Jio World Plaza, Gate 6 & Gate 12, G Block Rd, G Block BKC, Bandra Kurla Complex, Bandra East, Mumbai, Maharashtra 400055',
                'state': 'MAHARASHTRA',
                'contact_email': 'warehouse.maharashtra@thebookies.com',
                'contact_phone': '022-98765432'
            },
            {
                'name': 'Co-operative Warehouse (Punjab)',
                'address': 'Chandigarh Industrial Area, Phase 1, Chandigarh, Punjab 160002',
                'state': 'PUNJAB',
                'contact_email': 'warehouse.punjab@thebookies.com',
                'contact_phone': '0172-87654321'
            },
            {
                'name': 'Eastside Storage (Gujarat)',
                'address': 'Ahmedabad Industrial Estate, Phase 2, Ahmedabad, Gujarat 380001',
                'state': 'GUJARAT',
                'contact_email': 'warehouse.gujarat@thebookies.com',
                'contact_phone': '079-76543210'
            },
            {
                'name': 'Downtown Reserve (Rajasthan)',
                'address': 'Jaipur Industrial Area, Phase 3, Jaipur, Rajasthan 302001',
                'state': 'RAJASTHAN',
                'contact_email': 'warehouse.rajasthan@thebookies.com',
                'contact_phone': '0141-65432109'
            }
        ]

        warehouses = {}
        for warehouse_data in warehouses_data:
            warehouse, created = Warehouse.objects.get_or_create(
                name=warehouse_data['name'],
                defaults=warehouse_data
            )
            warehouses[warehouse.state] = warehouse

            if created:
                self.stdout.write(self.style.SUCCESS(f'Created warehouse: {warehouse.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Warehouse already exists: {warehouse.name}'))

        # Create storage locations
        storage_locations_data = [
            # Central Warehouse (Maharashtra) - Zone A
            {'warehouse_state': 'MAHARASHTRA', 'zone_code': 'A', 'shelf_number': '01', 'bin_number': '01', 'description': 'Fantasy'},
            {'warehouse_state': 'MAHARASHTRA', 'zone_code': 'A', 'shelf_number': '02', 'bin_number': '02', 'description': 'Horror'},
            {'warehouse_state': 'MAHARASHTRA', 'zone_code': 'A', 'shelf_number': '03', 'bin_number': '01', 'description': 'Thriller, Mystery, Crime'},
            {'warehouse_state': 'MAHARASHTRA', 'zone_code': 'A', 'shelf_number': '04', 'bin_number': '02', 'description': 'Romance'},
            {'warehouse_state': 'MAHARASHTRA', 'zone_code': 'A', 'shelf_number': '05', 'bin_number': '01', 'description': 'Biography'},
            
            # Co-operative Warehouse (Punjab) - Zone B
            {'warehouse_state': 'PUNJAB', 'zone_code': 'B', 'shelf_number': '01', 'bin_number': '01', 'description': 'Fantasy'},
            {'warehouse_state': 'PUNJAB', 'zone_code': 'B', 'shelf_number': '02', 'bin_number': '02', 'description': 'Horror'},
            {'warehouse_state': 'PUNJAB', 'zone_code': 'B', 'shelf_number': '03', 'bin_number': '01', 'description': 'Thriller, Mystery, Crime'},
            {'warehouse_state': 'PUNJAB', 'zone_code': 'B', 'shelf_number': '04', 'bin_number': '02', 'description': 'Romance'},
            {'warehouse_state': 'PUNJAB', 'zone_code': 'B', 'shelf_number': '05', 'bin_number': '01', 'description': 'Biography'},
            
            # Eastside Storage (Gujarat) - Zone C
            {'warehouse_state': 'GUJARAT', 'zone_code': 'C', 'shelf_number': '01', 'bin_number': '01', 'description': 'Fantasy'},
            {'warehouse_state': 'GUJARAT', 'zone_code': 'C', 'shelf_number': '02', 'bin_number': '02', 'description': 'Horror'},
            {'warehouse_state': 'GUJARAT', 'zone_code': 'C', 'shelf_number': '03', 'bin_number': '01', 'description': 'Thriller, Mystery, Crime'},
            {'warehouse_state': 'GUJARAT', 'zone_code': 'C', 'shelf_number': '04', 'bin_number': '02', 'description': 'Romance'},
            {'warehouse_state': 'GUJARAT', 'zone_code': 'C', 'shelf_number': '05', 'bin_number': '01', 'description': 'Biography'},
            
            # Downtown Reserve (Rajasthan) - Zone D
            {'warehouse_state': 'RAJASTHAN', 'zone_code': 'D', 'shelf_number': '01', 'bin_number': '01', 'description': 'Fantasy'},
            {'warehouse_state': 'RAJASTHAN', 'zone_code': 'D', 'shelf_number': '02', 'bin_number': '02', 'description': 'Horror'},
            {'warehouse_state': 'RAJASTHAN', 'zone_code': 'D', 'shelf_number': '03', 'bin_number': '01', 'description': 'Thriller, Mystery, Crime'},
            {'warehouse_state': 'RAJASTHAN', 'zone_code': 'D', 'shelf_number': '04', 'bin_number': '02', 'description': 'Romance'},
            {'warehouse_state': 'RAJASTHAN', 'zone_code': 'D', 'shelf_number': '05', 'bin_number': '01', 'description': 'Biography'},
        ]

        storage_locations = {}
        for location_data in storage_locations_data:
            warehouse = warehouses[location_data['warehouse_state']]
            storage_location, created = StorageLocation.objects.get_or_create(
                warehouse=warehouse,
                zone_code=location_data['zone_code'],
                shelf_number=location_data['shelf_number'],
                bin_number=location_data['bin_number'],
                defaults={'description': location_data['description']}
            )
            
            key = f"{warehouse.state}_{location_data['zone_code']}_{location_data['shelf_number']}_{location_data['bin_number']}"
            storage_locations[key] = storage_location

            if created:
                self.stdout.write(f'Created storage location: {storage_location}')
            else:
                self.stdout.write(f'Storage location already exists: {storage_location}')

        # Create warehouse inventory for all products
        products = Product.objects.all()
        
        for product in products:
            # Assign each product to all warehouses with quantity 500
            for warehouse in warehouses.values():
                # Get a storage location for this warehouse (use first available)
                storage_location = StorageLocation.objects.filter(warehouse=warehouse).first()
                
                if storage_location:
                    inventory, created = WarehouseInventory.objects.get_or_create(
                        warehouse=warehouse,
                        product=product,
                        storage_location=storage_location,
                        defaults={'quantity': 500}
                    )

                    if created:
                        self.stdout.write(f'Created inventory: {product.title} in {warehouse.name} (Qty: 500)')
                    else:
                        self.stdout.write(f'Inventory already exists: {product.title} in {warehouse.name}')

        self.stdout.write(self.style.SUCCESS('Warehouse setup completed successfully!'))
