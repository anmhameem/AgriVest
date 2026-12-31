"""F9 API integration verification; temporary inventory and sales are rolled back."""
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client, override_settings
from marketplace.sql_db import one
from marketplace.management.commands.seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help='Verify crop listings, order authorization, stock reservations, cancellations and revenue records.'

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def handle(self,*args,**options):
        def expect(r,code,label):
            if r.status_code!=code:raise CommandError(f'{label}: expected HTTP {code}, got {r.status_code}: {r.content[:300]}')
            return r.json()
        def login(role,n):
            c=Client(enforce_csrf_checks=True);csrf=expect(c.get('/api/auth/csrf/'),200,'CSRF')['csrf_token']
            r=expect(c.post('/api/auth/login/',{'email':f'{role}{n}@agrivest.test','password':DEMO_PASSWORD},content_type='application/json',HTTP_X_CSRFTOKEN=csrf),200,'Login')
            return c,r['csrf_token']
        def post(a,path,data):return a[0].post('/api/'+path+'/',data,content_type='application/json',HTTP_X_CSRFTOKEN=a[1])
        def patch(a,path,data):return a[0].patch('/api/'+path+'/',__import__('json').dumps(data),content_type='application/json',HTTP_X_CSRFTOKEN=a[1])
        def get(a,path):return a[0].get('/api/'+path+'/')
        cache.delete('agrivest:login:127.0.0.1')
        before=one('SELECT COUNT(*) AS n FROM `CROP_LISTING`')['n'],one('SELECT COUNT(*) AS n FROM `ORDER`')['n'],one('SELECT COUNT(*) AS n FROM `SALE`')['n']
        pid=one('SELECT Project_ID FROM PROJECT WHERE Title=%s',['Jashore Winter Vegetable Farm'])['project_id']
        with transaction.atomic():
            f=login('farmer',2);other_f=login('farmer',1);b=login('buyer',1);other_b=login('buyer',2);i=login('investor',1)
            row={'project_id':pid,'crop_name':'Temporary tomato','price_per_kg':'50.50','available_quantity':'100.000'}
            expect(post(b,'listings',row),403,'Buyer cannot publish listing')
            expect(post(other_f,'listings',row),404,'Other farmer cannot publish for project')
            listing=expect(post(f,'listings',row),201,'Create listing')['listing'];lid=listing['id']
            expect(patch(other_f,f'listings/{lid}',{'price_per_kg':1}),404,'Other farmer cannot edit')
            expect(patch(f,f'listings/{lid}',{'visible':False}),200,'Hide listing')
            expect(get(b,f'listings/{lid}'),404,'Hidden listing')
            expect(patch(f,f'listings/{lid}',{'visible':True}),200,'Show listing')
            self.stdout.write('PASS: listing publication, ownership, stock and visibility')
            def order(qty):return {'items':[{'listing_id':lid,'quantity':qty}]}
            expect(post(i,'orders',order(1)),403,'Investor cannot order')
            expect(post(b,'orders',order(101)),409,'Stock limit')
            first=expect(post(b,'orders',order(25)),201,'Reserve inventory')['order'];oid=first['id']
            if first['total_amount']!='1262.50':raise CommandError('Incorrect order subtotal')
            stock=expect(get(b,f'listings/{lid}'),200,'Inventory')['listing']['available_quantity']
            if stock!='75.000':raise CommandError('Stock reservation mismatch')
            expect(get(other_b,f'orders/{oid}'),404,'Buyer privacy')
            expect(get(other_f,f'orders/{oid}'),404,'Farmer privacy')
            expect(post(b,f'orders/{oid}/decision',{'decision':'cancel'}),200,'Buyer cancellation')
            stock=expect(get(b,f'listings/{lid}'),200,'Restored inventory')['listing']['available_quantity']
            if stock!='100.000':raise CommandError('Cancelled stock was not restored')
            expect(post(b,f'orders/{oid}/decision',{'decision':'cancel'}),409,'No duplicate restoration')
            self.stdout.write('PASS: atomic inventory reservation and cancellation, private order access')
            second=expect(post(b,'orders',order(20)),201,'New order')['order'];oid=second['id']
            expect(post(b,f'orders/{oid}/decision',{'decision':'confirm'}),403,'Buyer cannot confirm')
            expect(post(f,f'orders/{oid}/decision',{'decision':'complete'}),409,'Require confirmation')
            expect(post(f,f'orders/{oid}/decision',{'decision':'confirm'}),200,'Farmer confirmation')
            expect(patch(f,f'listings/{lid}',{'price_per_kg':60}),200,'New listing price')
            done=expect(post(f,f'orders/{oid}/decision',{'decision':'complete'}),200,'Complete order')['order']
            if done['status']!='Completed' or done['total_amount']!='1010.00':raise CommandError('Order price was not preserved')
            sale=one('SELECT Project_ID,Revenue_Amount FROM SALE WHERE Order_ID=%s AND Item_No=1',[oid])
            if sale['project_id']!=pid or str(sale['revenue_amount'])!='1010.00':raise CommandError('Revenue amount or project mismatch')
            expect(post(f,f'orders/{oid}/decision',{'decision':'complete'}),409,'No duplicate revenue')
            expect(post(f,f'orders/{oid}/decision',{'decision':'cancel'}),409,'Completed order cannot be canceled')
            self.stdout.write('PASS: confirmation, fulfillment, captured purchase price and unique sale records')
            transaction.set_rollback(True)
        if (one('SELECT COUNT(*) AS n FROM `CROP_LISTING`')['n'],one('SELECT COUNT(*) AS n FROM `ORDER`')['n'],one('SELECT COUNT(*) AS n FROM `SALE`')['n'])!=before:raise CommandError('Test records retained')
        cache.delete('agrivest:login:127.0.0.1')
        self.stdout.write(self.style.SUCCESS('F9 verified. No test records retained.'))
