"""F5–F7: farm management, profit distribution and reviews, using SQL."""
from decimal import Decimal, ROUND_DOWN
from django.db import transaction
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from marketplace.auth_api import require_auth
from marketplace.api_utils import ApiError, endpoint, body, integer, decimal, text, day, json
from marketplace.sql_db import rows, one, execute, insert
from marketplace.sql_projects_api import found, lock_project, money

CENT=Decimal('0.01')
def scalar(sql,params):return one(sql,params)['n']
def next_sale(pid):return scalar('SELECT COALESCE(MAX(Sale_No),0)+1 AS n FROM SALE WHERE Project_ID=%s',[pid])
def finances(pid):
    expense=money(scalar('SELECT SUM(Amount) AS n FROM EXPENSE WHERE Project_ID=%s',[pid]))
    revenue=money(scalar('SELECT SUM(Revenue_Amount) AS n FROM SALE WHERE Project_ID=%s',[pid]))
    paid=money(scalar('SELECT SUM(D.Profit_Amount) AS n FROM PROFIT_DISTRIBUTION D JOIN INVESTMENT I ON D.Investment_ID=I.Investment_ID WHERE I.Project_ID=%s',[pid]))
    return {'expenses':expense,'revenue':revenue,'net_profit':revenue-expense,'distributed_profit':paid}
def active_date(p,d):
    if d<p['start_date'] or d>timezone.localdate():raise ApiError('Record date must be between project start and today.')
def last_progress(pid):
    # The custom MySQL cursor adapter escapes this literal percent identifier.
    return one('SELECT Update_No, `Progress_%` AS progress_percent FROM PROGRESS_UPDATE WHERE Project_ID=%s ORDER BY Update_No DESC LIMIT 1',[pid])
RECORD='SELECT Record_ID AS id,Crop,Season_Year,Expenses,Revenue,Revenue-Expenses AS profit FROM FARMING_RECORD'
@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer')
@endpoint
def farm_records(request):
    uid=request.agrivest_user.pk
    if request.method=='GET':return json({'records':rows(RECORD+' WHERE Farmer_ID=%s ORDER BY Record_ID DESC LIMIT 100',[uid])})
    d=body(request)
    rid=insert('INSERT INTO FARMING_RECORD (Farmer_ID,Crop,Season_Year,Expenses,Revenue) VALUES (%s,%s,%s,%s,%s)',[uid,text(d,'crop',100),text(d,'season_year',40),decimal(d,'expenses'),decimal(d,'revenue')])
    return json({'record':one(RECORD+' WHERE Record_ID=%s',[rid])},201)

@never_cache
@require_http_methods(['GET'])
@require_auth('farmer','investor')
@endpoint
def management(request,project_id):
    uid=request.agrivest_user.pk
    if request.agrivest_role=='farmer':
        p=found(one('SELECT Status FROM PROJECT WHERE Project_ID=%s AND Farmer_ID=%s',[project_id,uid]))
    else:
        p=found(one("SELECT P.Status FROM PROJECT P WHERE P.Project_ID=%s AND EXISTS (SELECT 1 FROM INVESTMENT I WHERE I.Project_ID=P.Project_ID AND I.Investor_ID=%s AND I.Status IN ('Confirmed','Completed'))",[project_id,uid]))
    return json({'project_id':project_id,'status':p['status'],'finance':finances(project_id),
      'expenses':rows('SELECT Expense_No,Category,Amount,Expense_Date FROM EXPENSE WHERE Project_ID=%s ORDER BY Expense_No',[project_id]),
      'progress':rows('SELECT Update_No,Description,`Progress_%` AS progress_percent,Update_Date FROM PROGRESS_UPDATE WHERE Project_ID=%s ORDER BY Update_No',[project_id]),
      'sales':rows('SELECT Sale_No,Order_ID,Item_No,Sale_Date,Revenue_Amount FROM SALE WHERE Project_ID=%s ORDER BY Sale_No',[project_id])})

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def expenses(request,project_id):
    d=body(request);category=text(d,'category',100);amount=decimal(d,'amount',positive=True);when=day(d,'expense_date')
    with transaction.atomic():
        p=lock_project(project_id,request.agrivest_user.pk)
        if p['status']!='In Progress':raise ApiError('Expenses can only be added to an active project.',409)
        active_date(p,when)
        n=scalar('SELECT COALESCE(MAX(Expense_No),0)+1 AS n FROM EXPENSE WHERE Project_ID=%s',[project_id])
        execute('INSERT INTO EXPENSE (Project_ID,Expense_No,Category,Amount,Expense_Date) VALUES (%s,%s,%s,%s,%s)',[project_id,n,category,amount,when])
        return json({'expense_no':n,'finance':finances(project_id)},201)

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def progress(request,project_id):
    d=body(request);desc=text(d,'description',8000);percent=decimal(d,'progress_percent',2,5)
    if percent>100:raise ApiError('Progress must be between 0 and 100 percent.')
    with transaction.atomic():
        p=lock_project(project_id,request.agrivest_user.pk)
        if p['status']!='In Progress':raise ApiError('Progress can only be updated for an active project.',409)
        last=last_progress(project_id)
        if last and percent<last['progress_percent']:raise ApiError('Progress cannot decrease.',409)
        n=1 if last is None else last['update_no']+1
        execute('INSERT INTO PROGRESS_UPDATE (Project_ID,Update_No,Description,`Progress_%`) VALUES (%s,%s,%s,%s)',[project_id,n,desc,percent])
        return json({'update_no':n,'progress_percent':percent,'description':desc},201)

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def project_status(request,project_id):
    desired=body(request).get('status')
    with transaction.atomic():
        p=lock_project(project_id,request.agrivest_user.pk)
        if p['status']=='Funded' and desired=='In Progress':
            if p['start_date']>timezone.localdate():raise ApiError('Project start date has not arrived.',409)
        elif p['status']=='In Progress' and desired=='Completed':
            last=last_progress(project_id)
            if last is None or last['progress_percent']!=100:raise ApiError('Record 100% progress before completion.',409)
            execute("UPDATE INVESTMENT SET Status='Completed' WHERE Project_ID=%s AND Status='Confirmed'",[project_id])
            execute("UPDATE INVESTMENT SET Status='Rejected' WHERE Project_ID=%s AND Status='Pending'",[project_id])
        else:raise ApiError('Allowed transitions: Funded to In Progress to Completed.',409)
        execute('UPDATE PROJECT SET Status=%s WHERE Project_ID=%s',[desired,project_id])
        return json({'project_id':project_id,'status':desired})

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def direct_sales(request,project_id):
    d=body(request);amount=decimal(d,'revenue_amount',positive=True);when=day(d,'sale_date')
    with transaction.atomic():
        p=lock_project(project_id,request.agrivest_user.pk)
        if p['status'] not in ('In Progress','Completed'):raise ApiError('Sales require an active or completed project.',409)
        active_date(p,when);n=next_sale(project_id)
        execute('INSERT INTO SALE (Project_ID,Sale_No,Sale_Date,Revenue_Amount) VALUES (%s,%s,%s,%s)',[project_id,n,when,amount])
        return json({'sale_no':n,'finance':finances(project_id)},201)

DIST='SELECT Distribution_No,Profit_Amount,Distribution_Date FROM PROFIT_DISTRIBUTION'
def agreed_share(inv):
    params=[inv['project_id'],inv['investor_id']]
    a=rows("SELECT A.Negotiation_ID,A.Profit_Share FROM AGREEMENT A JOIN NEGOTIATION N ON A.Negotiation_ID=N.Negotiation_ID WHERE N.Project_ID=%s AND N.Investor_ID=%s AND N.Status='Agreed' LIMIT 2",params)
    if len(a)!=1 or scalar("SELECT COUNT(*) AS n FROM INVESTMENT WHERE Project_ID=%s AND Investor_ID=%s AND Status IN ('Confirmed','Completed')",params)!=1:raise ApiError('A unique agreed negotiation and investment are required before distribution.',409)
    o=rows("SELECT Investment_Amount FROM OFFER WHERE Negotiation_ID=%s AND Status='Accepted' LIMIT 2",[a[0]['negotiation_id']])
    if len(o)!=1 or o[0]['investment_amount']!=inv['amount']:raise ApiError('Accepted offer amount does not match the investment.',409)
    return a[0]['profit_share']

@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer','investor')
@endpoint
def distributions(request,investment_id):
    cond='P.Farmer_ID=%s' if request.agrivest_role=='farmer' else 'I.Investor_ID=%s'
    inv=found(one('SELECT I.Project_ID FROM INVESTMENT I JOIN PROJECT P ON I.Project_ID=P.Project_ID WHERE I.Investment_ID=%s AND '+cond,[investment_id,request.agrivest_user.pk]))
    if request.method=='GET':return json({'investment_id':investment_id,'distributions':rows(DIST+' WHERE Investment_ID=%s ORDER BY Distribution_No',[investment_id])})
    if request.agrivest_role!='farmer':raise ApiError('Only the project farmer may record distributions.',403)
    amount=decimal(body(request),'profit_amount',positive=True)
    with transaction.atomic():
        p=lock_project(inv['project_id'],request.agrivest_user.pk)
        inv=found(one('SELECT Project_ID,Investor_ID,Amount,Status FROM INVESTMENT WHERE Investment_ID=%s AND Project_ID=%s FOR UPDATE',[investment_id,p['id']]))
        if p['status']!='Completed' or inv['status']!='Completed':raise ApiError('Project and investment must be completed first.',409)
        share=agreed_share(inv);f=finances(p['id']);profit=max(Decimal(0),f['net_profit'])
        cap=(profit*share/100).quantize(CENT,rounding=ROUND_DOWN)
        paid=money(scalar('SELECT SUM(Profit_Amount) AS n FROM PROFIT_DISTRIBUTION WHERE Investment_ID=%s',[investment_id]))
        if paid+amount>cap or f['distributed_profit']+amount>profit:raise ApiError('Distribution exceeds the remaining agreed or realized profit.',409)
        n=scalar('SELECT COALESCE(MAX(Distribution_No),0)+1 AS n FROM PROFIT_DISTRIBUTION WHERE Investment_ID=%s',[investment_id])
        execute('INSERT INTO PROFIT_DISTRIBUTION (Investment_ID,Distribution_No,Profit_Amount) VALUES (%s,%s,%s)',[investment_id,n,amount])
        return json({'distribution':one(DIST+' WHERE Investment_ID=%s AND Distribution_No=%s',[investment_id,n]),'remaining_entitlement':cap-paid-amount},201)

REV='SELECT R.Review_ID AS id,R.Investment_ID,R.Reviewer_ID,U.Name AS reviewer_name,R.Reviewed_User_ID,R.Rating,R.Comment,R.Review_Date FROM REVIEW R JOIN `USER` U ON R.Reviewer_ID=U.User_ID'
@never_cache
@require_http_methods(['GET','POST'])
@require_auth()
@endpoint
def reviews(request):
    uid=request.agrivest_user.pk
    if request.method=='GET':
        try:uid=int(request.GET.get('user_id',uid))
        except ValueError:raise ApiError('Invalid user ID.')
        found(one('SELECT User_ID FROM `USER` WHERE User_ID=%s',[uid]))
        summary=one('SELECT AVG(Rating) AS average_rating,COUNT(*) AS review_count FROM REVIEW WHERE Reviewed_User_ID=%s',[uid])
        if summary['average_rating'] is not None:summary['average_rating']=float(summary['average_rating'])
        return json({'reviews':rows(REV+' WHERE R.Reviewed_User_ID=%s ORDER BY R.Review_ID DESC LIMIT 100',[uid]),**summary})
    if request.agrivest_role not in ('farmer','investor'):raise ApiError('Only investment participants may review.',403)
    d=body(request);rating=integer(d,'rating',1,5);comment=text(d,'comment',4000,False);iid=integer(d,'investment_id')
    with transaction.atomic():
        inv=found(one('SELECT I.Investor_ID,I.Status,P.Status AS project_status,P.Farmer_ID FROM INVESTMENT I JOIN PROJECT P ON I.Project_ID=P.Project_ID WHERE I.Investment_ID=%s FOR UPDATE',[iid]))
        if inv['status']!='Completed' or inv['project_status']!='Completed':raise ApiError('Reviews require a completed investment.',409)
        if request.agrivest_role=='farmer' and inv['farmer_id']==uid:other=inv['investor_id']
        elif request.agrivest_role=='investor' and inv['investor_id']==uid:other=inv['farmer_id']
        else:raise ApiError('You are not a participant in this investment.',403)
        if one('SELECT Review_ID FROM REVIEW WHERE Investment_ID=%s AND Reviewer_ID=%s',[iid,uid]):raise ApiError('You have already reviewed this investment.',409)
        rid=insert('INSERT INTO REVIEW (Investment_ID,Reviewer_ID,Reviewed_User_ID,Rating,Comment) VALUES (%s,%s,%s,%s,%s)',[iid,uid,other,rating,comment])
        return json({'review':one(REV+' WHERE R.Review_ID=%s',[rid])},201)
