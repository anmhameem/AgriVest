"""F3 and F4 API integration checks, rolled back after verification."""
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client, override_settings
from marketplace.sql_db import one
from marketplace.management.commands.seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help='Verify negotiation and private messaging workflows without retaining test records.'

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def handle(self,*args,**options):
        def expect(r,code,label):
            if r.status_code!=code: raise CommandError(f'{label}: expected HTTP {code}, got {r.status_code}: {r.content[:300]}')
            return r.json()
        def login(role,n):
            client=Client(enforce_csrf_checks=True)
            csrf=expect(client.get('/api/auth/csrf/'),200,'CSRF')['csrf_token']
            result=expect(client.post('/api/auth/login/',{'email':f'{role}{n}@agrivest.test','password':DEMO_PASSWORD},content_type='application/json',HTTP_X_CSRFTOKEN=csrf),200,'Login')
            return client,result['csrf_token'],result['user']['id']
        def post(a,path,data): return a[0].post('/api/'+path+'/',data,content_type='application/json',HTTP_X_CSRFTOKEN=a[1])
        def get(a,path): return a[0].get('/api/'+path+'/')
        cache.delete('agrivest:login:127.0.0.1')
        before=one('SELECT COUNT(*) AS n FROM `NEGOTIATION`')['n'],one('SELECT COUNT(*) AS n FROM `CONVERSATION`')['n'],one('SELECT COUNT(*) AS n FROM `MESSAGE`')['n']
        with transaction.atomic():
            farmer=login('farmer',1); other_farmer=login('farmer',2); investor=login('investor',2); other_investor=login('investor',1);buyer=login('buyer',1)
            pid=one('SELECT Project_ID FROM PROJECT WHERE Title=%s',['Bogura Boro Rice Cultivation'])['project_id']
            n=expect(post(investor,'negotiations',{'project_id':pid}),201,'Start negotiation')['negotiation'];nid=n['id']
            expect(post(investor,'negotiations',{'project_id':pid}),409,'Duplicate open negotiation')
            expect(get(other_investor,f'negotiations/{nid}'),404,'Investor privacy')
            expect(get(other_farmer,f'negotiations/{nid}'),404,'Farmer privacy')
            expect(get(buyer,f'negotiations/{nid}'),403,'Buyer role isolation')
            expect(post(investor,f'negotiations/{nid}/offers',{'investment_amount':10000,'profit_share':101}),400,'Invalid share')
            first=expect(post(investor,f'negotiations/{nid}/offers',{'investment_amount':15000,'profit_share':15}),201,'First offer')['offer']['offer_no']
            second=expect(post(investor,f'negotiations/{nid}/offers',{'investment_amount':20000,'profit_share':20}),201,'Revised offer')['offer']['offer_no']
            expect(post(farmer,f'negotiations/{nid}/offers/{first}/decision',{'decision':'accept','investment_term':'Test terms'}),409,'Superseded offer rejected')
            expect(post(other_farmer,f'negotiations/{nid}/offers/{second}/decision',{'decision':'accept','investment_term':'Test terms'}),404,'Not project owner')
            result=expect(post(farmer,f'negotiations/{nid}/offers/{second}/decision',{'decision':'accept','investment_term':'Temporary agreement'}),200,'Agreement')['negotiation']
            if result['status']!='Agreed' or result['agreement'] is None: raise CommandError('Agreement did not persist')
            expect(post(investor,f'negotiations/{nid}/offers',{'investment_amount':100,'profit_share':1}),409,'Closed negotiation')
            self.stdout.write('PASS: negotiation, offer revision, participant privacy and agreement acceptance')
            c=expect(post(investor,'conversations',{'participant_id':farmer[2]}),201,'Start conversation')['conversation'];cid=c['id']
            expect(post(farmer,'conversations',{'participant_id':investor[2]}),200,'Reuse conversation')
            expect(get(other_farmer,f'conversations/{cid}/messages'),404,'Conversation privacy')
            expect(post(buyer,f'conversations/{cid}/messages',{'message_text':'Blocked'}),403,'Buyer role isolation')
            expect(post(investor,f'conversations/{cid}/messages',{'message_text':'Temporary message'}),201,'Investor message')
            data=expect(get(farmer,f'conversations/{cid}/messages'),200,'Read conversation')
            if data['conversation']['unread_count']!=1 or data['messages'][0]['sender_id']!=investor[2]:raise CommandError('Message metadata mismatch')
            expect(post(farmer,f'conversations/{cid}/read',{}),200,'Mark as read')
            expect(post(farmer,f'conversations/{cid}/messages',{'message_text':'Temporary reply'}),201,'Farmer reply')
            data=expect(get(investor,f'conversations/{cid}/messages'),200,'Message thread')
            if len(data['messages'])!=2 or not data['messages'][0]['read_status'] or data['conversation']['unread_count']!=1: raise CommandError('Thread/read status mismatch')
            self.stdout.write('PASS: conversation reuse, messages, read receipts and role/participant privacy')
            transaction.set_rollback(True)
        if (one('SELECT COUNT(*) AS n FROM `NEGOTIATION`')['n'],one('SELECT COUNT(*) AS n FROM `CONVERSATION`')['n'],one('SELECT COUNT(*) AS n FROM `MESSAGE`')['n'])!=before:raise CommandError('Temporary records retained')
        cache.delete('agrivest:login:127.0.0.1')
        self.stdout.write(self.style.SUCCESS('F3 and F4 verified. No test records retained.'))
