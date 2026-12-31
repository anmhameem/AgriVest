"""F3 and F4: direct SQL negotiation and messaging workflows."""
from django.db import transaction
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from marketplace.auth_api import require_auth
from marketplace.api_utils import ApiError, endpoint, body, integer, decimal, text, json
from marketplace.sql_db import rows, one, execute, insert
from marketplace.sql_projects_api import found, lock_project, approved_funding

NEG = """SELECT N.Negotiation_ID AS id,N.Project_ID,P.Title AS project_title,
 F.Name AS farmer_name,N.Investor_ID,U.Name AS investor_name,N.Start_Date,N.Status
 FROM NEGOTIATION N JOIN PROJECT P ON P.Project_ID=N.Project_ID
 JOIN `USER` F ON F.User_ID=P.Farmer_ID JOIN `USER` U ON U.User_ID=N.Investor_ID"""
CONV = """SELECT C.Conversation_ID AS id,C.Farmer_ID,F.Name AS farmer_name,
 C.Investor_ID,I.Name AS investor_name,C.Created_At FROM CONVERSATION C
 JOIN `USER` F ON F.User_ID=C.Farmer_ID JOIN `USER` I ON I.User_ID=C.Investor_ID"""
MSG = "SELECT Message_No,Sender_ID,Message_Text,Sent_At,Read_Status FROM MESSAGE"
def neg_filter(request):
    return 'N.Investor_ID=%s' if request.agrivest_role=='investor' else 'P.Farmer_ID=%s'
def neg_by_id(request,nid):
    return found(one(NEG+' WHERE '+neg_filter(request)+' AND N.Negotiation_ID=%s',[request.agrivest_user.pk,nid]))
def neg_data(n):
    n['offers']=rows('SELECT Offer_No,Investment_Amount,Profit_Share,Offer_Date,Status FROM OFFER WHERE Negotiation_ID=%s ORDER BY Offer_No',[n['id']])
    n['agreement']=one('SELECT Agreement_No,Investment_Term,Profit_Share,Agreement_Date FROM AGREEMENT WHERE Negotiation_ID=%s',[n['id']])
    return n

@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer','investor')
@endpoint
def negotiations(request):
    uid=request.agrivest_user.pk
    if request.method=='GET':
        return json({'negotiations':[neg_data(n) for n in rows(NEG+' WHERE '+neg_filter(request)+' ORDER BY N.Negotiation_ID DESC LIMIT 100',[uid])]})
    if request.agrivest_role!='investor':raise ApiError('Only investors initiate negotiations.',403)
    pid=integer(body(request),'project_id')
    with transaction.atomic():
        p=lock_project(pid)
        if p['status']!='Seeking Funding':raise ApiError('Project is no longer seeking funding.',409)
        if one("SELECT Negotiation_ID FROM NEGOTIATION WHERE Investor_ID=%s AND Project_ID=%s AND Status IN ('Open','Agreed')",[uid,pid]):raise ApiError('An open or agreed negotiation already exists for this project.',409)
        nid=insert("INSERT INTO NEGOTIATION (Investor_ID,Project_ID,Status) VALUES (%s,%s,'Open')",[uid,pid])
        return json({'negotiation':neg_data(neg_by_id(request,nid))},201)

@never_cache
@require_http_methods(['GET'])
@require_auth('farmer','investor')
@endpoint
def negotiation_detail(request,negotiation_id):
    return json({'negotiation':neg_data(neg_by_id(request,negotiation_id))})

@never_cache
@require_http_methods(['POST'])
@require_auth('investor')
@endpoint
def create_offer(request,negotiation_id):
    d=body(request);amount=decimal(d,'investment_amount',positive=True);share=decimal(d,'profit_share',2,5)
    if share>100:raise ApiError('Profit share must be between 0 and 100 percent.')
    with transaction.atomic():
        candidate=neg_by_id(request,negotiation_id);p=lock_project(candidate['project_id'])
        n=found(one('SELECT Status FROM NEGOTIATION WHERE Negotiation_ID=%s AND Investor_ID=%s FOR UPDATE',[negotiation_id,request.agrivest_user.pk]))
        if n['status']!='Open' or p['status']!='Seeking Funding' or amount>p['funding_target']-approved_funding(p['id']):raise ApiError('Negotiation is closed or offer exceeds remaining funding.',409)
        seq=one('SELECT COALESCE(MAX(Offer_No),0)+1 AS n FROM OFFER WHERE Negotiation_ID=%s',[negotiation_id])['n']
        execute("UPDATE OFFER SET Status='Superseded' WHERE Negotiation_ID=%s AND Status='Pending'",[negotiation_id])
        execute("INSERT INTO OFFER (Negotiation_ID,Offer_No,Investment_Amount,Profit_Share,Status) VALUES (%s,%s,%s,%s,'Pending')",[negotiation_id,seq,amount,share])
        return json({'offer':{'offer_no':seq,'investment_amount':amount,'profit_share':share,'status':'Pending'}},201)

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def offer_decision(request,negotiation_id,offer_no):
    d=body(request);decision=d.get('decision')
    if decision not in ('accept','reject'):raise ApiError('decision must be accept or reject.')
    terms=text(d,'investment_term',10000) if decision=='accept' else None
    with transaction.atomic():
        candidate=neg_by_id(request,negotiation_id);p=lock_project(candidate['project_id'],request.agrivest_user.pk)
        n=found(one('SELECT Status FROM NEGOTIATION WHERE Negotiation_ID=%s FOR UPDATE',[negotiation_id]))
        offer=found(one('SELECT Investment_Amount,Profit_Share,Status FROM OFFER WHERE Negotiation_ID=%s AND Offer_No=%s FOR UPDATE',[negotiation_id,offer_no]))
        if n['status']!='Open' or offer['status']!='Pending':raise ApiError('Offer is no longer pending.',409)
        if decision=='accept':
            if p['status']!='Seeking Funding' or offer['investment_amount']>p['funding_target']-approved_funding(p['id']):raise ApiError('Offer cannot be accepted for the current funding status.',409)
            already=one('SELECT COALESCE(SUM(A.Profit_Share),0) AS total FROM AGREEMENT A JOIN NEGOTIATION N ON A.Negotiation_ID=N.Negotiation_ID WHERE N.Project_ID=%s',[p['id']])['total']
            if already+offer['profit_share']>100:raise ApiError('Combined agreed profit shares would exceed 100 percent.',409)
            execute('INSERT INTO AGREEMENT (Negotiation_ID,Agreement_No,Investment_Term,Profit_Share) VALUES (%s,1,%s,%s)',[negotiation_id,terms,offer['profit_share']])
            execute("UPDATE NEGOTIATION SET Status='Agreed' WHERE Negotiation_ID=%s",[negotiation_id])
            execute("UPDATE OFFER SET Status='Superseded' WHERE Negotiation_ID=%s AND Status='Pending' AND Offer_No<>%s",[negotiation_id,offer_no])
        execute('UPDATE OFFER SET Status=%s WHERE Negotiation_ID=%s AND Offer_No=%s',['Accepted' if decision=='accept' else 'Rejected',negotiation_id,offer_no])
        return json({'negotiation':neg_data(neg_by_id(request,negotiation_id))})

def conv_filter(request):
    return 'C.Farmer_ID=%s' if request.agrivest_role=='farmer' else 'C.Investor_ID=%s'
def conv_by_id(request,cid):
    return found(one(CONV+' WHERE '+conv_filter(request)+' AND C.Conversation_ID=%s',[request.agrivest_user.pk,cid]))
def message_data(r):
    if r:r['read_status']=bool(r['read_status'])
    return r
def conv_data(c,uid):
    c['last_message']=message_data(one(MSG+' WHERE Conversation_ID=%s ORDER BY Message_No DESC LIMIT 1',[c['id']]))
    c['unread_count']=one('SELECT COUNT(*) AS n FROM MESSAGE WHERE Conversation_ID=%s AND Read_Status=0 AND Sender_ID<>%s',[c['id'],uid])['n']
    return c

@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer','investor')
@endpoint
def conversations(request):
    uid=request.agrivest_user.pk
    if request.method=='GET':return json({'conversations':[conv_data(c,uid) for c in rows(CONV+' WHERE '+conv_filter(request)+' ORDER BY C.Conversation_ID DESC LIMIT 100',[uid])]})
    other=integer(body(request),'participant_id')
    if other==uid:raise ApiError('Cannot initiate a conversation with yourself.')
    fid,iid=(uid,other) if request.agrivest_role=='farmer' else (other,uid)
    with transaction.atomic():
        rows('SELECT User_ID FROM `USER` WHERE User_ID IN (%s,%s) ORDER BY User_ID FOR UPDATE',[fid,iid])
        found(one('SELECT User_ID FROM FARMER WHERE User_ID=%s',[fid]));found(one('SELECT User_ID FROM INVESTOR WHERE User_ID=%s',[iid]))
        c=one(CONV+' WHERE C.Farmer_ID=%s AND C.Investor_ID=%s ORDER BY C.Conversation_ID LIMIT 1',[fid,iid])
        if c:return json({'conversation':conv_data(c,uid)})
        cid=insert('INSERT INTO CONVERSATION (Farmer_ID,Investor_ID) VALUES (%s,%s)',[fid,iid])
        return json({'conversation':conv_data(conv_by_id(request,cid),uid)},201)

@never_cache
@require_http_methods(['GET','POST'])
@require_auth('farmer','investor')
@endpoint
def messages(request,conversation_id):
    uid=request.agrivest_user.pk
    if request.method=='GET':
        c=conv_by_id(request,conversation_id)
        data=rows(MSG+' WHERE Conversation_ID=%s ORDER BY Message_No DESC LIMIT 100',[conversation_id])
        return json({'conversation':conv_data(c,uid),'messages':[message_data(r) for r in reversed(data)]})
    message=text(body(request),'message_text',4000)
    with transaction.atomic():
        found(one('SELECT C.Conversation_ID FROM CONVERSATION C WHERE '+conv_filter(request)+' AND C.Conversation_ID=%s FOR UPDATE',[uid,conversation_id]))
        seq=one('SELECT COALESCE(MAX(Message_No),0)+1 AS n FROM MESSAGE WHERE Conversation_ID=%s',[conversation_id])['n']
        execute('INSERT INTO MESSAGE (Conversation_ID,Message_No,Sender_ID,Message_Text) VALUES (%s,%s,%s,%s)',[conversation_id,seq,uid,message])
        return json({'message':message_data(one(MSG+' WHERE Conversation_ID=%s AND Message_No=%s',[conversation_id,seq]))},201)

@never_cache
@require_http_methods(['POST'])
@require_auth('farmer','investor')
@endpoint
def mark_read(request,conversation_id):
    conv_by_id(request,conversation_id)
    return json({'marked_read':execute('UPDATE MESSAGE SET Read_Status=1 WHERE Conversation_ID=%s AND Read_Status=0 AND Sender_ID<>%s',[conversation_id,request.agrivest_user.pk])})
