import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ten_transportes.settings')
django.setup()

from usuarios.models import Rol, Usuario
from operadores.models import Region, CategoriaLicencia
from django.contrib.auth.hashers import make_password

def setup_roles():
    """Crear roles del sistema"""
    roles = [
        {'nombre': 'cliente', 'descripcion': 'Cliente que solicita servicios de transporte'},
        {'nombre': 'empresa', 'descripcion': 'Empresa de transporte especial'},
        {'nombre': 'operador', 'descripcion': 'Conductor/Operador de vehículos'},
        {'nombre': 'administrador', 'descripcion': 'Administrador del sistema'},
    ]
    
    for rol_data in roles:
        rol, created = Rol.objects.get_or_create(
            nombre=rol_data['nombre'],
            defaults={'descripcion': rol_data['descripcion']}
        )
        print(f"✓ Rol '{rol.nombre}' {'creado' if created else 'ya existe'}")

def setup_regiones():
    """Crear regiones de Colombia"""
    regiones = [
        'Andina', 'Caribe', 'Pacífica', 'Orinoquía', 'Amazonía', 'Insular'
    ]
    
    for nombre in regiones:
        region, created = Region.objects.get_or_create(nombre=nombre)
        print(f"✓ Región '{region.nombre}' {'creada' if created else 'ya existe'}")

def setup_categorias_licencia():
    """Crear categorías de licencia de conducción"""
    categorias = [
        {'codigo': 'A1', 'descripcion': 'Motocicletas hasta 125cc'},
        {'codigo': 'A2', 'descripcion': 'Motocicletas, motociclos y mototriciclos'},
        {'codigo': 'B1', 'descripcion': 'Automóviles, motocarros, cuatrimotos y camperos'},
        {'codigo': 'B2', 'descripcion': 'Camionetas y microbuses'},
        {'codigo': 'B3', 'descripcion': 'Vehículos de transporte público de pasajeros'},
        {'codigo': 'C1', 'descripcion': 'Camiones rígidos, busetas y buses'},
        {'codigo': 'C2', 'descripcion': 'Vehículos articulados o con remolque'},
        {'codigo': 'C3', 'descripcion': 'Vehículos de carga pesada y extrapesada'},
    ]
    
    for cat_data in categorias:
        categoria, created = CategoriaLicencia.objects.get_or_create(
            codigo=cat_data['codigo'],
            defaults={'descripcion': cat_data['descripcion']}
        )
        print(f"✓ Categoría '{categoria.codigo}' {'creada' if created else 'ya existe'}")

def crear_admin():
    """Crear usuario administrador por defecto"""
    rol_admin = Rol.objects.get(nombre='administrador')
    
    admin, created = Usuario.objects.get_or_create(
        email='admin@ten.com',
        defaults={
            'nombre': 'Administrador',
            'telefono': '3000000000',
            'password': make_password('Admin123*'),
            'rol': rol_admin,
            'is_active': True,
            'email_verificado': True
        }
    )
    
    if created:
        print(f"\n✓ Usuario administrador creado")
        print(f"  Email: admin@ten.com")
        print(f"  Contraseña: Admin123*")
    else:
        print(f"\n✓ Usuario administrador ya existe")

if __name__ == '__main__':
    print("=== Configuración Inicial de TEN Transportes ===\n")
    
    print("1. Creando roles...")
    setup_roles()
    
    print("\n2. Creando regiones...")
    setup_regiones()
    
    print("\n3. Creando categorías de licencia...")
    setup_categorias_licencia()
    
    print("\n4. Creando usuario administrador...")
    crear_admin()
    
    print("\n=== ✓ Configuración completada ===")
