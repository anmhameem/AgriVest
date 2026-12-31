"""Integration checks for F5–F7, followed by rollback of temporary updates."""
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client, override_settings
from django.utils import timezone
from marketplace.sql_db import one
from marketplace.management.commands.seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help='Verify farm records, financial calculations, progress, distributions, portfolios and reviews.'

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def handle(self,*args,**options):
        def expect(r,code,label):
            if r.status_code!=code: raise CommandError(f'{label}: expected HTTP {code}, got {r.status_code}: {r.content[:300]}')
            return r.json()
        def login(role,n):
            c=Client(enforce_csrf_checks=True);csrf=expect(c.get('/api/auth/csrf/'),200,'CSRF')['csrf_token']
            r=expect(c.post('/api/auth/login/',{'email':f'{role}{n}@agrivest.test','password':DEMO_PASSWORD},content_type='application/json',HTTP_X_CSRFTOKEN=csrf),200,'Login')
            return c,r['csrf_token']
        def post(a,path,data):return a[0].post('/api/'+path+'/',data,content_type='application/json',HTTP_X_CSRFTOKEN=a[1])
        def get(a,path):return a[0].get('/api/'+path+'/')
        cache.delete('agrivest:login:127.0.0.1')
        p=one('SELECT Project_ID,Status,Farmer_ID FROM PROJECT WHERE Title=%s',['Jashore Winter Vegetable Farm']);pid=p['project_id'];before=p['status']
        inv=one('SELECT Investment_ID FROM INVESTMENT WHERE Project_ID=%s AND Status=%s',[pid,'Confirmed']);iid=inv['investment_id'];today=str(timezone.localdate())
        with transaction.atomic():
            f=login('farmer',2);other_f=login('farmer',1);i=login('investor',2);other_i=login('investor',1);buyer=login('buyer',1)
            record=expect(post(f,'farm-records',{'crop':'Temporary crop','season_year':'Test season','expenses':100,'revenue':250}),201,'Farm record')['record']
            if record['profit']!='150.00':raise CommandError('Historical profit mismatch')
            expect(get(other_i,f'projects/{pid}/management'),404,'No unrelated investor access')
            expect(post(other_f,f'projects/{pid}/expenses',{'category':'Blocked','amount':100,'expense_date':today}),404,'Owner-only expense')
            expect(post(f,f'projects/{pid}/expenses',{'category':'Temporary labor','amount':2000,'expense_date':today}),201,'Expense')
            expect(post(f,f'projects/{pid}/progress',{'description':'Temporary regression','progress_percent':10}),409,'Reject regressing progress')
            expect(post(f,f'projects/{pid}/status',{'status':'Completed'}),409,'Reject early completion')
            expect(post(f,f'projects/{pid}/sales',{'revenue_amount':60000,'sale_date':today}),201,'Direct sale')
            finance=expect(get(i,f'projects/{pid}/management'),200,'Investor management')['finance']
            if finance['net_profit']!='28000.00':raise CommandError(f'Incorrect project finance: {finance}')
            expect(post(f,f'projects/{pid}/progress',{'description':'Temporary completion','progress_percent':100}),201,'Progress 100%')
            expect(post(f,f'projects/{pid}/status',{'status':'Completed'}),200,'Complete project')
            self.stdout.write('PASS: farm records, expenses, sales, financial calculation, progress and completion')
            expect(post(i,f'investments/{iid}/distributions',{'profit_amount':100}),403,'Investor cannot record payout')
            expect(post(f,f'investments/{iid}/distributions',{'profit_amount':14000.01}),409,'Reject beyond agreed share')
            result=expect(post(f,f'investments/{iid}/distributions',{'profit_amount':10000}),201,'Record payout')
            if result['remaining_entitlement']!='4000.00':raise CommandError('Entitlement mismatch')
            expect(post(f,f'investments/{iid}/distributions',{'profit_amount':4000.01}),409,'Reject excessive remaining payout')
            expect(get(i,f'investments/{iid}/distributions'),200,'Read distributions')
            portfolio=expect(get(i,'portfolio'),200,'Portfolio')
            if portfolio['total_profit_received']!='18000.00':raise CommandError('Portfolio total mismatch')
            self.stdout.write('PASS: agreed payout limit, actual realized profit, farmer authorization and investor portfolio')
            review={'investment_id':iid,'rating':5,'comment':'Temporary review'}
            expect(post(other_i,'reviews',review),403,'Unrelated investor cannot review')
            expect(post(buyer,'reviews',review),403,'Buyer cannot review investments')
            expect(post(i,'reviews',review),201,'Investor review')
            expect(post(i,'reviews',review),409,'Duplicate review')
            expect(post(f,'reviews',review),201,'Farmer review')
            result=expect(i[0].get('/api/reviews/',{'user_id':p['farmer_id']}),200,'Received reviews')
            if result['review_count']!=1:raise CommandError('Review count mismatch')
            self.stdout.write('PASS: completed investment reviews, participant authorization and duplicate prevention')
            transaction.set_rollback(True)
        p=one('SELECT Status FROM PROJECT WHERE Project_ID=%s',[pid])
        if p['status']!=before:raise CommandError('Test project changes were not rolled back')
        cache.delete('agrivest:login:127.0.0.1')
        self.stdout.write(self.style.SUCCESS('F5, F6 and F7 verified. No test records retained.'))
