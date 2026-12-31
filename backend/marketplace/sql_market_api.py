"""F9: crop listings and orders using direct parameterized SQL."""
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from marketplace.auth_api import require_auth
from marketplace.api_utils import ApiError, endpoint, body, integer, decimal, text, json
from marketplace.sql_db import rows, one, execute, insert
from marketplace.sql_projects_api import found, lock_project
from marketplace.sql_farm_api import next_sale

CENT=Decimal('0.01');MAX_MONEY=Decimal('10000000000000');MAX_STOCK=Decimal('1000000000')
LISTING="""SELECT L.Listing_ID AS id,L.Project_ID,P.Title AS project_title,P.Farmer_ID,U.Name AS farmer_name,
 L.Crop_Name,L.Price_Per_Kg,L.Available_Quantity,L.Listing_Date,L.Status
 FROM CROP_LISTING L JOIN PROJECT P ON L.Project_ID=P.Project_ID JOIN `USER` U ON P.Farmer_ID=U.User_ID JOIN FARMLAND F ON P.Land_ID=F.Land_ID"""
ORDER_SQL="""SELECT O.Order_ID AS id,O.Buyer_ID,U.Name AS buyer_name,O.Order_Date,O.Total_Amount,O.Status
 FROM `ORDER` O JOIN `USER` U ON O.Buyer_ID=U.User_ID"""
ITEMS="""SELECT I.Item_No,I.Listing_ID,L.Crop_Name,L.Project_ID,P.Farmer_ID,U.Name AS farmer_name,I.Quantity,I.Unit_Price
 FROM ORDER_ITEM I JOIN CROP_LISTING L ON I.Listing_ID=L.Listing_ID JOIN PROJECT P ON P.Project_ID=L.Project_ID JOIN `USER` U ON U.User_ID=P.Farmer_ID"""
def listing(lid):return found(one(LISTING+' WHERE L.Listing_ID=%s',[lid]))
def order_filter(request):
    return 'O.Buyer_ID=%s' if request.agrivest_role=='buyer' else 'EXISTS (SELECT 1 FROM ORDER_ITEM I JOIN CROP_LISTING L ON I.Listing_ID=L.Listing_ID JOIN PROJECT P ON P.Project_ID=L.Project_ID WHERE I.Order_ID=O.Order_ID AND P.Farmer_ID=%s)'
def order_by_id(oid):return found(one(ORDER_SQL+' WHERE O.Order_ID=%s',[oid]))
def items_for(oid):return rows(ITEMS+' WHERE I.Order_ID=%s ORDER BY I.Item_No',[oid])
def line_total(q,p):return (q*p).quantize(CENT,rounding=ROUND_HALF_UP)
def order_data(o):
    o['items']=items_for(o['id'])
    for i in o['items']:
        i.pop('farmer_id');i['subtotal']=line_total(i['quantity'],i['unit_price'])
    return o
def placeholders(values):return ','.join(['%s']*len(values))

@never_cache
@require_http_methods(['GET','POST'])
@require_auth()
@endpoint
def listings(request):
    if request.method=='GET':
        params=[]
        if request.GET.get('mine')=='1':
            if request.agrivest_role!='farmer':raise ApiError('Only farmers manage listings.',403)
            condition='P.Farmer_ID=%s';params.append(request.agrivest_user.pk)
        else:condition="L.Status='Available' AND L.Available_Quantity>0"
        term=request.GET.get('q','').strip()[:100]
        if term:
            condition+=' AND (LOCATE(LOWER(%s),LOWER(L.Crop_Name))>0 OR LOCATE(LOWER(%s),LOWER(P.Title))>0 OR LOCATE(LOWER(%s),LOWER(F.Location))>0)';params.extend([term]*3)
        return json({'listings':rows(LISTING+' WHERE '+condition+' ORDER BY L.Listing_ID DESC LIMIT 100',params)})
    if request.agrivest_role!='farmer':raise ApiError('Only farmers can publish crop listings.',403)
    d=body(request);name=text(d,'crop_name',100);price=decimal(d,'price_per_kg',positive=True);stock=decimal(d,'available_quantity',3,12,positive=True)
    with transaction.atomic():
        p=lock_project(integer(d,'project_id'),request.agrivest_user.pk)
        if p['status'] not in ('In Progress','Completed'):raise ApiError('Crop listings require an active or completed project.',409)
        lid=insert("INSERT INTO CROP_LISTING (Project_ID,Crop_Name,Price_Per_Kg,Available_Quantity,Status) VALUES (%s,%s,%s,%s,'Available')",[p['id'],name,price,stock])
        return json({'listing':listing(lid)},201)

@never_cache
@require_http_methods(['GET','PATCH'])
@require_auth()
@endpoint
def listing_detail(request,listing_id):
    if request.method=='GET':
        r=listing(listing_id)
        if r['status']!='Available' and not(request.agrivest_role=='farmer' and r['farmer_id']==request.agrivest_user.pk):raise ApiError('Listing is not available.',404)
        return json({'listing':r})
    if request.agrivest_role!='farmer':raise ApiError('Only farmers may update listings.',403)
    d=body(request)
    with transaction.atomic():
        candidate=listing(listing_id);lock_project(candidate['project_id'],request.agrivest_user.pk)
        r=found(one('SELECT Crop_Name,Price_Per_Kg,Available_Quantity,Status FROM CROP_LISTING WHERE Listing_ID=%s FOR UPDATE',[listing_id]))
        if 'crop_name' in d:r['crop_name']=text(d,'crop_name',100)
        if 'price_per_kg' in d:r['price_per_kg']=decimal(d,'price_per_kg',positive=True)
        if 'available_quantity' in d:r['available_quantity']=decimal(d,'available_quantity',3,12)
        if 'visible' in d:
            if type(d['visible']) is not bool:raise ApiError('visible must be true or false.')
            r['status']=('Available' if r['available_quantity']>0 else 'Sold Out') if d['visible'] else 'Hidden'
        elif r['status']!='Hidden':r['status']='Available' if r['available_quantity']>0 else 'Sold Out'
        execute('UPDATE CROP_LISTING SET Crop_Name=%s,Price_Per_Kg=%s,Available_Quantity=%s,Status=%s WHERE Listing_ID=%s',[r['crop_name'],r['price_per_kg'],r['available_quantity'],r['status'],listing_id])
        return json({'listing':listing(listing_id)})

@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer','buyer')
@endpoint
def orders(request):
    uid=request.agrivest_user.pk
    if request.method=='GET':return json({'orders':[order_data(o) for o in rows(ORDER_SQL+' WHERE '+order_filter(request)+' ORDER BY O.Order_ID DESC LIMIT 100',[uid])]})
    if request.agrivest_role!='buyer':raise ApiError('Only buyers can place an order.',403)
    items=body(request).get('items')
    if not isinstance(items,list) or not 1<=len(items)<=30 or not all(isinstance(x,dict) for x in items):raise ApiError('Provide 1–30 order items.')
    quantities={}
    for i in items:
        lid=integer(i,'listing_id');qty=decimal(i,'quantity',3,12,positive=True)
        if lid in quantities:raise ApiError('Each listing must appear only once in an order.')
        quantities[lid]=qty
    ids=sorted(quantities);ph=placeholders(ids)
    with transaction.atomic():
        candidates=rows('SELECT Project_ID FROM CROP_LISTING WHERE Listing_ID IN ('+ph+')',ids)
        if len(candidates)!=len(ids):raise ApiError('A listing was not found.',404)
        pids=sorted({r['project_id'] for r in candidates});projects={pid:lock_project(pid) for pid in pids}
        stock=rows('SELECT Listing_ID AS id,Project_ID,Crop_Name,Price_Per_Kg,Available_Quantity,Status FROM CROP_LISTING WHERE Listing_ID IN ('+ph+') ORDER BY Listing_ID FOR UPDATE',ids)
        if len({projects[r['project_id']]['farmer_id'] for r in stock})!=1:raise ApiError('Place separate orders for different farmers. Each order has one fulfillment status.')
        total=Decimal('0.00')
        for r in stock:
            qty=quantities[r['id']]
            if r['status']!='Available' or qty>r['available_quantity']:raise ApiError(f"Insufficient available stock for {r['crop_name']}.",409)
            subtotal=line_total(qty,r['price_per_kg'])
            if subtotal<=0 or subtotal>=MAX_MONEY:raise ApiError('Order item total is outside the supported monetary range.')
            total+=subtotal
        if total>=MAX_MONEY:raise ApiError('Order total exceeds the supported monetary range.')
        oid=insert("INSERT INTO `ORDER` (Buyer_ID,Total_Amount,Status) VALUES (%s,%s,'Pending')",[uid,total])
        for n,r in enumerate(stock,1):
            qty=quantities[r['id']];remaining=r['available_quantity']-qty
            execute('INSERT INTO ORDER_ITEM (Order_ID,Item_No,Listing_ID,Quantity,Unit_Price) VALUES (%s,%s,%s,%s,%s)',[oid,n,r['id'],qty,r['price_per_kg']])
            execute('UPDATE CROP_LISTING SET Available_Quantity=%s,Status=%s WHERE Listing_ID=%s',[remaining,'Sold Out' if remaining==0 else r['status'],r['id']])
        return json({'order':order_data(order_by_id(oid))},201)

@never_cache
@require_http_methods(['GET'])
@require_auth('farmer','buyer')
@endpoint
def order_detail(request,order_id):
    o=found(one(ORDER_SQL+' WHERE O.Order_ID=%s AND '+order_filter(request),[order_id,request.agrivest_user.pk]))
    return json({'order':order_data(o)})

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer','buyer')
@endpoint
def order_decision(request,order_id):
    decision=body(request).get('decision')
    if decision not in ('confirm','complete','cancel'):raise ApiError('Choose confirm, complete or cancel.')
    uid=request.agrivest_user.pk
    with transaction.atomic():
        o=found(one('SELECT Buyer_ID,Status FROM `ORDER` WHERE Order_ID=%s FOR UPDATE',[order_id]))
        items=items_for(order_id);farmers={i['farmer_id'] for i in items}
        if request.agrivest_role=='buyer':
            if o['buyer_id']!=uid:raise ApiError('Record not found.',404)
            if decision!='cancel':raise ApiError('Only the farmer may confirm or complete orders.',403)
        elif farmers!={uid}:raise ApiError('Record not found.',404)
        for pid in sorted({i['project_id'] for i in items}):lock_project(pid)
        if not items:raise ApiError('Order has no items.',409)
        if decision=='confirm':
            if o['status']!='Pending':raise ApiError('Only pending orders may be confirmed.',409)
            status='Confirmed'
        elif decision=='cancel':
            allowed=('Pending',) if request.agrivest_role=='buyer' else ('Pending','Confirmed')
            if o['status'] not in allowed:raise ApiError('Order cannot be cancelled in its current status.',409)
            for i in sorted(items,key=lambda i:i['listing_id']):
                r=found(one('SELECT Available_Quantity,Status FROM CROP_LISTING WHERE Listing_ID=%s FOR UPDATE',[i['listing_id']]))
                remaining=r['available_quantity']+i['quantity']
                if remaining>=MAX_STOCK:raise ApiError('Restored stock exceeds the supported inventory range.',409)
                execute('UPDATE CROP_LISTING SET Available_Quantity=%s,Status=%s WHERE Listing_ID=%s',[remaining,'Available' if r['status']=='Sold Out' else r['status'],i['listing_id']])
            status='Cancelled'
        else:
            if o['status']!='Confirmed':raise ApiError('Confirm the order before completing it.',409)
            for i in items:
                if one('SELECT Sale_No FROM SALE WHERE Order_ID=%s AND Item_No=%s',[order_id,i['item_no']]):raise ApiError('A sale already exists for this item.',409)
                execute('INSERT INTO SALE (Project_ID,Sale_No,Order_ID,Item_No,Sale_Date,Revenue_Amount) VALUES (%s,%s,%s,%s,%s,%s)',[i['project_id'],next_sale(i['project_id']),order_id,i['item_no'],timezone.localdate(),line_total(i['quantity'],i['unit_price'])])
            status='Completed'
        execute('UPDATE `ORDER` SET Status=%s WHERE Order_ID=%s',[status,order_id])
        return json({'order':order_data(order_by_id(order_id))})
