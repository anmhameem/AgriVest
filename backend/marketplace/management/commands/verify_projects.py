"""Read/write API smoke tests for F1, F2 and F8; temporary data is rolled back."""
from datetime import date, timedelta
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client, override_settings
from marketplace.sql_db import one
from marketplace.management.commands.seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help = 'Verify project, investment and watchlist workflows using the demo accounts.'

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def handle(self, *args, **options):
        def expect(response, code, label):
            if response.status_code != code:
                raise CommandError(f'{label}: expected {code}, got {response.status_code}: {response.content[:200]}')
            return response.json()
        def login(email):
            client=Client(enforce_csrf_checks=True)
            csrf=expect(client.get('/api/auth/csrf/'),200,'CSRF')['csrf_token']
            r=expect(client.post('/api/auth/login/',{'email':email,'password':DEMO_PASSWORD},content_type='application/json',HTTP_X_CSRFTOKEN=csrf),200,'Login')
            return client,r['csrf_token']
        def send(account,method,path,data=None):
            client,csrf=account
            return client.generic(method,'/api/'+path+'/',data=__import__('json').dumps(data or {}),content_type='application/json',HTTP_X_CSRFTOKEN=csrf)
        cache.delete('agrivest:login:127.0.0.1')
        before=one('SELECT COUNT(*) AS n FROM PROJECT')['n']
        with transaction.atomic():
            farmer=login('farmer1@agrivest.test'); other_farmer=login('farmer2@agrivest.test')
            investor=login('investor1@agrivest.test'); buyer=login('buyer1@agrivest.test')
            land=expect(send(farmer,'POST','farmlands',{'location':'Temporary test land','area':'1.250'}),201,'Create land')['farmland']
            data={'land_id':land['id'],'title':'Temporary API Project','description':'Temporary automated API verification','funding_target':'1000.00','projected_profit':'100.00','start_date':str(date.today()),'end_date':str(date.today()+timedelta(days=60)), 'resources':[{'resource_type':'Seeds','quantity':'2.000','estimated_cost':'300.00'}]}
            data['images'] = [{'image_url': 'https://drive.google.com/file/d/DemoPhoto1/view', 'caption': 'Test field'}]
            expect(send(investor,'POST','projects',data),403,'Investor cannot create project')
            expect(send(other_farmer,'POST','projects',data),404,'Another farmer cannot use land')
            p=expect(send(farmer,'POST','projects',data),201,'Create project')['project']; pid=p['id']
            image = {'image_url': 'https://drive.google.com/file/d/DemoPhoto2/view', 'caption': 'Second test photo'}
            expect(send(other_farmer,'POST',f'projects/{pid}/images',image),404,'Other farmer cannot add image')
            expect(send(investor,'POST',f'projects/{pid}/images',image),403,'Investor cannot add image')
            expect(send(farmer,'POST',f'projects/{pid}/images',{'image_url':'javascript:alert(1)'}),400,'Invalid image URL')
            result = expect(send(farmer,'POST',f'projects/{pid}/images',image),201,'Add project image')
            if result['image']['image_no'] != 2: raise CommandError('Image number mismatch')
            expect(send(farmer,'POST',f'projects/{pid}/images',image),200,'Idempotent image link')
            expect(send(farmer,'POST',f'projects/{pid}/resources',{'resource_type':'Fertilizer','quantity':1,'estimated_cost':20}),201,'Add resource')
            detail=expect(send(investor,'GET',f'projects/{pid}'),200,'Project detail')['project']
            if len(detail['resources'])!=2: raise CommandError('Resource count mismatch')
            if len(detail['images'])!=2 or detail['cover_image']!=data['images'][0]['image_url']: raise CommandError('Image count or cover mismatch')
            self.stdout.write('PASS: project images, cover, duplicate link and ownership checks')
            expect(send(other_farmer,'PATCH',f'projects/{pid}',{'title':'Not authorized'}),404,'Owner-only edits')
            expect(send(farmer,'PATCH',f'projects/{pid}',{'title':'Temporary renamed project'}),200,'Edit project')
            result=expect(investor[0].get('/api/projects/?q=Temporary+renamed'),200,'Project discovery')
            if not any(x['id']==pid for x in result['projects']): raise CommandError('Discovery did not return created project')
            self.stdout.write('PASS: farmland, project creation, resource management, edits and discovery')
            expect(send(investor,'POST','watchlist',{'project_id':pid}),201,'Add bookmark')
            expect(send(investor,'POST','watchlist',{'project_id':pid}),200,'Idempotent bookmark')
            expect(send(buyer,'POST','watchlist',{'project_id':pid}),403,'Role isolation')
            rows=expect(send(investor,'GET','watchlist'),200,'Watchlist')['watchlist']
            if not any(x['project']['id']==pid for x in rows): raise CommandError('Bookmark missing')
            expect(send(investor,'DELETE',f'watchlist/{pid}'),200,'Remove bookmark')
            self.stdout.write('PASS: add, list, remove bookmarks and role isolation')
            expect(send(investor,'POST','investments',{'project_id':pid,'amount':'1000.01'}),409,'Reject oversized investment')
            row=expect(send(investor,'POST','investments',{'project_id':pid,'amount':1000}),201,'Submit investment')['investment']
            expect(send(other_farmer,'POST',f"investments/{row['id']}/decision",{'decision':'confirm'}),404,'Other farmer cannot confirm')
            expect(send(farmer,'POST',f"investments/{row['id']}/decision",{'decision':'confirm'}),200,'Confirm investment')
            detail=expect(send(investor,'GET',f'projects/{pid}'),200,'Funded project')['project']
            if detail['status']!='Funded' or detail['funded_amount']!='1000.00': raise CommandError(f'Unexpected funding status: {detail}')
            expect(send(investor,'POST','investments',{'project_id':pid,'amount':1}),409,'Prevent overfunding')
            expect(send(buyer,'GET','investments'),403,'Buyer investment access denied')
            self.stdout.write('PASS: submit, confirm, ownership checks and overfunding protection')
            transaction.set_rollback(True)
        if one('SELECT COUNT(*) AS n FROM PROJECT')['n']!=before: raise CommandError('Temporary projects were retained')
        cache.delete('agrivest:login:127.0.0.1')
        self.stdout.write(self.style.SUCCESS('F1, F2 and F8 verified. No test records retained.'))
