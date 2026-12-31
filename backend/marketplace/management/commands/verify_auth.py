"""Exercise authentication through HTTP requests; roll back temporary registrations."""
from uuid import uuid4

from django.contrib.auth.hashers import check_password
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client, override_settings

from marketplace.sql_db import one
from marketplace.management.commands.seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help = 'Test CSRF, login, profiles, registration and logout using real DB queries. Temporary users roll back.'

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def handle(self, *args, **options):
        def expect(response, status, label):
            if response.status_code != status:
                raise CommandError(f'{label}: expected HTTP {status}, got {response.status_code}: {response.content[:300]}')
            return response.json()

        def token(client):
            return expect(client.get('/api/auth/csrf/'), 200, 'CSRF token')['csrf_token']

        def post(client, path, payload, csrf):
            return client.post('/api/auth/'+path+'/', payload, content_type='application/json', HTTP_X_CSRFTOKEN=csrf)

        cache.delete('agrivest:login:127.0.0.1')
        before = one('SELECT COUNT(*) AS n FROM `USER`')['n']
        with transaction.atomic():
            client = Client(enforce_csrf_checks=True)
            expect(client.get('/api/auth/me/'), 401, 'Unauthenticated profile')
            expect(client.post('/api/auth/login/', {}, content_type='application/json'), 403, 'Missing CSRF')
            self.stdout.write('PASS: unauthenticated and missing-CSRF requests rejected')
            for role in ('farmer','investor','buyer'):
                client=Client(enforce_csrf_checks=True)
                csrf=token(client)
                email=f'{role}1@agrivest.test'
                expect(post(client,'login',{'email':email,'password':'wrong-password'},csrf),401,'Wrong password')
                result=expect(post(client,'login',{'email':email,'password':DEMO_PASSWORD},csrf),200,'Demo login')
                if result['user']['role'] != role or 'password_hash' in result['user']:
                    raise CommandError('Incorrect role or password hash exposed.')
                me=expect(client.get('/api/auth/me/'),200,'Authenticated profile')['user']
                if me['email'] != email or me['role'] != role:
                    raise CommandError('Authenticated profile mismatch.')
                expect(post(client,'logout',{},result['csrf_token']),200,'Logout')
                expect(client.get('/api/auth/me/'),401,'After logout')
                self.stdout.write(f'PASS: {role} demo login, profile and logout')
            for role,detail in [('farmer',{'farming_experience':3}),('investor',{'occupation':'Demo tester'}),('buyer',{'buyer_type':'Retailer'})]:
                client=Client(enforce_csrf_checks=True)
                csrf=token(client)
                email=f'{role}-{uuid4().hex}@example.test'
                password='Long!UniqueDemoPassword2026'
                payload={'name':'Temporary Test User','email':email,'password':password,'phone':'+8801000000099','role':role,**detail}
                result=expect(post(client,'register',payload,csrf),201,'Registration')
                user=one('SELECT User_ID,Password_Hash FROM `USER` WHERE Email=%s',[email])
                if not check_password(password,user['password_hash']):
                    raise CommandError('Password is not correctly hashed.')
                actual=[r for r in ('farmer','investor','buyer') if one(f'SELECT User_ID FROM `{r.upper()}` WHERE User_ID=%s',[user['user_id']])]
                if actual != [role] or result['user']['role'] != role:
                    raise CommandError('Registration did not create exactly one correct subtype.')
                expect(post(client,'register',payload,csrf),409,'Duplicate registration')
                result=expect(post(client,'login',{'email':email,'password':password},csrf),200,'New user login')
                expect(post(client,'logout',{},result['csrf_token']),200,'Logout')
                self.stdout.write(f'PASS: {role} registration, correct subtype, duplicate rejection and login')
            client=Client(enforce_csrf_checks=True)
            expect(post(client,'register',{'role':'admin'},token(client)),400,'Invalid role')
            transaction.set_rollback(True)
        if one('SELECT COUNT(*) AS n FROM `USER`')['n'] != before:
            raise CommandError('Temporary test users were not rolled back.')
        cache.delete('agrivest:login:127.0.0.1')
        self.stdout.write(self.style.SUCCESS('All authentication checks passed. No test data retained.'))
