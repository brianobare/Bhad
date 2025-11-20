from django.core.management.base import BaseCommand
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Create or update superuser with specified credentials'

    def handle(self, *args, **options):
        username = 'brian'
        email = 'sylvesterelijah065@gmail.com'
        password = 'Br&ank()'
        first_name = 'Brian'

        # Check if superuser already exists
        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
            user.email = email
            user.first_name = first_name
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Superuser "{username}" updated successfully'))
        else:
            user = User.objects.create_superuser(
                username=username,
                email=email,
                password=password
            )
            user.first_name = first_name
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Superuser "{username}" created successfully'))

        self.stdout.write(self.style.SUCCESS(f'✓ Name: {first_name}'))
        self.stdout.write(self.style.SUCCESS(f'✓ Email: {email}'))
        self.stdout.write(self.style.SUCCESS(f'✓ is_staff: {user.is_staff}'))
        self.stdout.write(self.style.SUCCESS(f'✓ is_superuser: {user.is_superuser}'))
        self.stdout.write(self.style.SUCCESS(f'✓ is_active: {user.is_active}'))
        self.stdout.write(self.style.SUCCESS(f'✓ Password: ****** (protected)'))
        self.stdout.write(self.style.SUCCESS(f'\n✓ Admin URL: http://127.0.0.1:8000/admin/'))
