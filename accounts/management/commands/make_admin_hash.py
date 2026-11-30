"""Print the two .env lines for the admin sign-in (login + password hash).

    python manage.py make_admin_hash

The password is typed hidden and is never stored or printed; only its hash is.
Paste the printed lines into the server's .env, then reload the web app.
"""

import getpass

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError

MIN_LENGTH = 12


class Command(BaseCommand):
    help = 'Prints FINACCOUNT_ADMIN_LOGIN and FINACCOUNT_ADMIN_PASSWORD_HASH for .env.'

    def add_arguments(self, parser):
        parser.add_argument('--login', help='Admin login (asked if omitted).')

    def handle(self, *args, **options):
        login = (options.get('login') or input('Admin login: ')).strip()
        if not login or any(ch.isspace() for ch in login):
            raise CommandError('The login must not be empty or contain spaces.')
        password = getpass.getpass('Password: ')
        if len(password) < MIN_LENGTH:
            raise CommandError(f'Use a password of at least {MIN_LENGTH} characters.')
        if getpass.getpass('Repeat password: ') != password:
            raise CommandError('The passwords do not match.')
        self.stdout.write('')
        self.stdout.write('Add these two lines to .env:')
        self.stdout.write(f'FINACCOUNT_ADMIN_LOGIN={login}')
        self.stdout.write(f'FINACCOUNT_ADMIN_PASSWORD_HASH={make_password(password)}')
