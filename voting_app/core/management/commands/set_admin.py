from django.core.management.base import BaseCommand
from django.conf import settings
import datetime


class Command(BaseCommand):
    help = 'Create or update the admin user (username marwan) in MongoDB'

    def handle(self, *args, **options):
        db = settings.MONGO_DB

        username = 'marwan'
        email = 'cocomelon308@gmail.com'
        password = '123'

        now = datetime.datetime.utcnow()

        result = db.utilisateurs.update_one(
            {'username': username},
            {'$set': {
                'username': username,
                'email': email,
                'password': password,
                'role': 'ADMIN',
                'date_creation': now,
            }},
            upsert=True
        )

        if result.upserted_id:
            self.stdout.write(self.style.SUCCESS(f'Admin user created with id {result.upserted_id}'))
        else:
            self.stdout.write(self.style.SUCCESS('Admin user updated (or already existed).'))
