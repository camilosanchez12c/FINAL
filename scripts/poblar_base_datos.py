import os
import django
import sys

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ten_transportes.settings')
django.setup()

from django.contrib.auth.hashers import make_password
from usuarios.models import Usuario, Rol
from empresas.models import Empresa, Region
from operadores.models import Operador, CategoriaLicencia
from vehiculos.models import TipoVehiculo

def crear_roles():
    print("Creando roles...")
    roles_data = [
        {'nombre': 'cliente', 'descripcion': 'Usuario que solicita servicios de transporte'},
        {'nombre': 'empresa', 'descripcion': 'Empresa transportadora que ofrece servicios'},
        {'nombre': 'operador', 'descripcion': 'Conductor/encargado operativo'},
        {'nombre': 'administrador', 'descripcion': 'Gestión global del sistema'},
    ]
    
    for rol_data in roles_data:
        rol, created = Rol.objects.get_or_create(
            nombre=rol_data['nombre'],
            defaults={'descripcion': rol_data['descripcion']}
        )
        if created:
            print(f"  ✓ Rol creado: {rol.nombre}")
        else:
            print(f"  - Rol ya existe: {rol.nombre}")

def crear_regiones():
    print("\nCreando regiones...")
    regiones_data = [
        'Bogotá D.C.',
        'Medellín',
        'Cali',
        'Barranquilla',
        'Cartagena',
        'Bucaramanga',
    ]
    
    for nombre_region in regiones_data:
        region, created = Region.objects.get_or_create(nombre=nombre_region)
        if created:
            print(f"  ✓ Región creada: {region.nombre}")
        else:
            print(f"  - Región ya existe: {region.nombre}")

def crear_categorias_licencia():
    print("\nCreando categorías de licencia...")
    categorias_data = [
        {'codigo': 'A1', 'descripcion': 'Motocicletas hasta 125cc'},
        {'codigo': 'A2', 'descripcion': 'Motocicletas de más de 125cc'},
        {'codigo': 'B1', 'descripcion': 'Automóviles, motocarros, cuatrimotos'},
        {'codigo': 'B2', 'descripcion': 'Camiones, buses'},
        {'codigo': 'B3', 'descripcion': 'Vehículos articulados'},
        {'codigo': 'C1', 'descripcion': 'Servicio público hasta 10 pasajeros'},
        {'codigo': 'C2', 'descripcion': 'Servicio público más de 10 pasajeros'},
        {'codigo': 'C3', 'descripcion': 'Servicio público articulados'},
    ]
    
    for cat_data in categorias_data:
        categoria, created = CategoriaLicencia.objects.get_or_create(
            codigo=cat_data['codigo'],
            defaults={'descripcion': cat_data['descripcion']}
        )
        if created:
            print(f"  ✓ Categoría creada: {categoria.codigo}")
        else:
            print(f"  - Categoría ya existe: {categoria.codigo}")

def crear_tipos_vehiculo():
    print("\nCreando tipos de vehículo...")
    tipos_data = [
        {'nombre': 'Automóvil', 'descripcion': 'Vehículo particular de 4 pasajeros', 'capacidad_pasajeros': 4},
        {'nombre': 'Van', 'descripcion': 'Vehículo tipo van de 10-15 pasajeros', 'capacidad_pasajeros': 12},
        {'nombre': 'Microbus', 'descripcion': 'Microbús de 16-25 pasajeros', 'capacidad_pasajeros': 20},
        {'nombre': 'Bus', 'descripcion': 'Bus de 26-45 pasajeros', 'capacidad_pasajeros': 35},
        {'nombre': 'Bus articulado', 'descripcion': 'Bus articulado de más de 45 pasajeros', 'capacidad_pasajeros': 50},
    ]
    
    for tipo_data in tipos_data:
        tipo, created = TipoVehiculo.objects.get_or_create(
            nombre=tipo_data['nombre'],
            defaults={
                'descripcion': tipo_data['descripcion'],
                'capacidad_pasajeros': tipo_data['capacidad_pasajeros']
            }
        )
        if created:
            print(f"  ✓ Tipo de vehículo creado: {tipo.nombre}")
        else:
            print(f"  - Tipo de vehículo ya existe: {tipo.nombre}")

def crear_admin():
    print("\nCreando usuario administrador...")
    
    # Verificar que existe el rol administrador
    try:
        rol_admin = Rol.objects.get(nombre='administrador')
    except Rol.DoesNotExist:
        print("  ✗ Error: No existe el rol 'administrador'. Ejecuta crear_roles() primero.")
        return
    
    # Eliminar admin anterior si existe
    Usuario.objects.filter(email='admin@ten.com').delete()
    
    # Crear nuevo admin
    admin = Usuario(
        nombre='Administrador',
        email='admin@ten.com',
        telefono='3000000000',
        rol=rol_admin,
        is_active=True,
        email_verificado=True
    )
    admin.password = make_password('Admin123*')
    admin.save()
    
    print(f"  ✓ Admin creado exitosamente!")
    print(f"    Email: admin@ten.com")
    print(f"    Contraseña: Admin123*")

def main():
    print("="*60)
    print("POBLACIÓN DE BASE DE DATOS - TEN TRANSPORTES")
    print("="*60)
    
    try:
        crear_roles()
        crear_regiones()
        crear_categorias_licencia()
        crear_tipos_vehiculo()
        crear_admin()
        
        print("\n" + "="*60)
        print("✓ BASE DE DATOS POBLADA EXITOSAMENTE")
        print("="*60)
        print("\nYa puedes iniciar sesión con:")
        print("  URL: http://127.0.0.1:8000/usuarios/login/")
        print("  Email: admin@ten.com")
        print("  Contraseña: Admin123*")
        print("  Tab: Administrador")
        
    except Exception as e:
        print(f"\n✗ Error al poblar la base de datos: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
