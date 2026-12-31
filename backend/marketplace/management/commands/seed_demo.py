"""Populate an empty AgriVest database with fictional, linked development data."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from marketplace.sql_db import one, insert, execute
from marketplace.management.commands.verify_models import TABLES

def insert_role(sql, params):
    execute(sql,params)
    return params[0]

DEMO_PASSWORD = 'AgriVestDemo!2026'  # Local demonstration accounts only.


class Command(BaseCommand):
    help = 'Seed all 24 AgriVest tables with fictional data. Refuses a nonempty database.'

    @transaction.atomic
    def handle(self, *args, **options):
        occupied = [table for table in TABLES if one(f'SELECT COUNT(*) AS n FROM `{table}`')['n']]
        if occupied:
            raise CommandError('Refusing to seed a nonempty database. Existing tables: ' + ', '.join(occupied))
        now = timezone.now()
        today = now.date()
        def ago(days):
            return today - timedelta(days=days)
        def time_ago(days):
            return now - timedelta(days=days)
        def account(name, role, number, city):
            return insert('INSERT INTO `USER` (`Name`,`Email`,`Password_Hash`,`Phone`,`Address`,`Registration_Date`) VALUES (%s,%s,%s,%s,%s,%s)', [name, f'{role}{number}@agrivest.test', make_password(DEMO_PASSWORD), f'+88010000000{number:02d}', city, time_ago(180)])

        fu1 = account('Rahim Uddin (Demo)', 'farmer', 1, 'Bogura')
        fu2 = account('Ayesha Begum (Demo)', 'farmer', 2, 'Jashore')
        iu1 = account('Nadia Hasan (Demo)', 'investor', 1, 'Dhaka')
        iu2 = account('Tanvir Ahmed (Demo)', 'investor', 2, 'Chattogram')
        bu1 = account('Karim Traders (Demo)', 'buyer', 1, 'Dhaka')
        bu2 = account('Fresh Basket (Demo)', 'buyer', 2, 'Khulna')
        f1 = insert_role('INSERT INTO `FARMER` (`User_ID`,`Farming_Experience`,`Verification_Status`) VALUES (%s,%s,%s)', [fu1, 12, 'Verified'])
        f2 = insert_role('INSERT INTO `FARMER` (`User_ID`,`Farming_Experience`,`Verification_Status`) VALUES (%s,%s,%s)', [fu2, 8, 'Verified'])
        i1 = insert_role('INSERT INTO `INVESTOR` (`User_ID`,`Occupation`,`Investment_Preference`) VALUES (%s,%s,%s)', [iu1, 'Engineer', 'Seasonal crops'])
        i2 = insert_role('INSERT INTO `INVESTOR` (`User_ID`,`Occupation`,`Investment_Preference`) VALUES (%s,%s,%s)', [iu2, 'Business owner', 'Vegetables and sustainable farming'])
        b1 = insert_role('INSERT INTO `BUYER` (`User_ID`,`Buyer_Type`) VALUES (%s,%s)', [bu1, 'Wholesaler'])
        b2 = insert_role('INSERT INTO `BUYER` (`User_ID`,`Buyer_Type`) VALUES (%s,%s)', [bu2, 'Retailer'])
        land1 = insert('INSERT INTO `FARMLAND` (`Farmer_ID`,`Location`,`Area`) VALUES (%s,%s,%s)', [f1, 'Shibganj, Bogura', Decimal('2.500')])
        land2 = insert('INSERT INTO `FARMLAND` (`Farmer_ID`,`Location`,`Area`) VALUES (%s,%s,%s)', [f2, 'Jhikargacha, Jashore', Decimal('1.750')])
        land3 = insert('INSERT INTO `FARMLAND` (`Farmer_ID`,`Location`,`Area`) VALUES (%s,%s,%s)', [f1, 'Sherpur, Bogura', Decimal('3.000')])
        p1 = insert('INSERT INTO `PROJECT` (`Farmer_ID`,`Land_ID`,`Title`,`Description`,`Funding_Target`,`Projected_Profit`,`Start_Date`,`End_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)', [f1, land1, 'Bogura Potato Harvest', 'Seasonal potato cultivation and wholesale harvest.', 100000, 40000, ago(125), ago(15), 'Completed'])
        p2 = insert('INSERT INTO `PROJECT` (`Farmer_ID`,`Land_ID`,`Title`,`Description`,`Funding_Target`,`Projected_Profit`,`Start_Date`,`End_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)', [f2, land2, 'Jashore Winter Vegetable Farm', 'Mixed winter vegetables using drip irrigation.', 80000, 25000, ago(25), today+timedelta(days=65), 'In Progress'])
        p3 = insert('INSERT INTO `PROJECT` (`Farmer_ID`,`Land_ID`,`Title`,`Description`,`Funding_Target`,`Projected_Profit`,`Start_Date`,`End_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)', [f1, land3, 'Bogura Boro Rice Cultivation', 'Funding for seed, fertilizer and irrigation.', 120000, 35000, today+timedelta(days=14), today+timedelta(days=140), 'Seeking Funding'])
        for project, resources in [(p1,[('Seed potatoes',500,35000),('Fertilizer',200,20000)]),
                                   (p2,[('Vegetable seedlings',3000,12000),('Drip irrigation kit',1,18000)]),
                                   (p3,[('Rice seeds',100,15000),('Fertilizer',400,35000)])]:
            for n,(kind,quantity,cost) in enumerate(resources,1):
                insert('INSERT INTO `RESOURCE_REQUEST` (`Project_ID`,`Resource_No`,`Resource_Type`,`Quantity`,`Estimated_Cost`) VALUES (%s,%s,%s,%s,%s)', [project, n, kind, quantity, cost])
        for project, slug, caption in [(p1,'potato','Potato field'),(p2,'vegetables','Winter vegetable farm'),(p3,'rice','Rice farmland')]:
            insert('INSERT INTO `PROJECT_IMAGE` (`Project_ID`,`Image_No`,`Image_URL`,`Caption`) VALUES (%s,%s,%s,%s)', [project, 1, f'/static/demo/{slug}.jpg', caption])

        inv1=insert('INSERT INTO `INVESTMENT` (`Investor_ID`,`Project_ID`,`Amount`,`Investment_Date`,`Status`) VALUES (%s,%s,%s,%s,%s)', [i1, p1, 60000, time_ago(130), 'Completed'])
        inv2=insert('INSERT INTO `INVESTMENT` (`Investor_ID`,`Project_ID`,`Amount`,`Investment_Date`,`Status`) VALUES (%s,%s,%s,%s,%s)', [i2, p1, 40000, time_ago(128), 'Completed'])
        insert('INSERT INTO `INVESTMENT` (`Investor_ID`,`Project_ID`,`Amount`,`Investment_Date`,`Status`) VALUES (%s,%s,%s,%s,%s)', [i2, p2, 80000, time_ago(30), 'Confirmed'])
        insert('INSERT INTO `INVESTMENT` (`Investor_ID`,`Project_ID`,`Amount`,`Investment_Date`,`Status`) VALUES (%s,%s,%s,%s,%s)', [i1, p3, 25000, time_ago(2), 'Pending'])
        for investor,project,amount,share,days,accepted in [(i1,p1,60000,40,135,True),(i2,p1,40000,20,133,True),(i2,p2,80000,50,35,True),(i1,p3,25000,15,3,False)]:
            neg=insert('INSERT INTO `NEGOTIATION` (`Investor_ID`,`Project_ID`,`Start_Date`,`Status`) VALUES (%s,%s,%s,%s)', [investor, project, time_ago(days), 'Agreed' if accepted else 'Open'])
            insert('INSERT INTO `OFFER` (`Negotiation_ID`,`Offer_No`,`Investment_Amount`,`Profit_Share`,`Offer_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s)', [neg, 1, amount, share, time_ago(days-1), 'Accepted' if accepted else 'Pending'])
            if accepted:
                insert('INSERT INTO `AGREEMENT` (`Negotiation_ID`,`Agreement_No`,`Investment_Term`,`Profit_Share`,`Agreement_Date`) VALUES (%s,%s,%s,%s,%s)', [neg, 1, 'Return principal and agreed share of realized net profit after harvest.', share, time_ago(days-2)])
        convo=insert('INSERT INTO `CONVERSATION` (`Farmer_ID`,`Investor_ID`,`Created_At`) VALUES (%s,%s,%s)', [f1, i1, time_ago(135)])
        for number,sender,body,days in [(1,iu1,'Could you share the potato harvest plan?',135),(2,fu1,'Yes, the field is ready and seed purchase is planned.',134),(3,fu1,'Harvest complete. Sales and profit have been recorded.',10)]:
            insert('INSERT INTO `MESSAGE` (`Conversation_ID`,`Message_No`,`Sender_ID`,`Message_Text`,`Sent_At`,`Read_Status`) VALUES (%s,%s,%s,%s,%s,%s)', [convo, number, sender, body, time_ago(days), True])
        convo2=insert('INSERT INTO `CONVERSATION` (`Farmer_ID`,`Investor_ID`,`Created_At`) VALUES (%s,%s,%s)', [f2, i2, time_ago(35)])
        insert('INSERT INTO `MESSAGE` (`Conversation_ID`,`Message_No`,`Sender_ID`,`Message_Text`,`Sent_At`,`Read_Status`) VALUES (%s,%s,%s,%s,%s,%s)', [convo2, 1, fu2, 'Seedlings have been transplanted successfully.', time_ago(12), False])
        insert('INSERT INTO `FARMING_RECORD` (`Farmer_ID`,`Crop`,`Season_Year`,`Expenses`,`Revenue`) VALUES (%s,%s,%s,%s,%s)', [f1, 'Potato', f'Autumn {today.year}', 100000, 140000])
        insert('INSERT INTO `FARMING_RECORD` (`Farmer_ID`,`Crop`,`Season_Year`,`Expenses`,`Revenue`) VALUES (%s,%s,%s,%s,%s)', [f2, 'Tomato', f'Winter {today.year-1}', 42000, 68000])
        for project, expenses in [(p1,[('Seed',35000,125),('Fertilizer',20000,110),('Labor',30000,40),('Irrigation and transport',15000,20)]),(p2,[('Seedlings',12000,25),('Irrigation equipment',18000,20)])]:
            for n,(category,amount,days) in enumerate(expenses,1):
                insert('INSERT INTO `EXPENSE` (`Project_ID`,`Expense_No`,`Category`,`Amount`,`Expense_Date`) VALUES (%s,%s,%s,%s,%s)', [project, n, category, amount, ago(days)])
        for project,updates in [(p1,[(125,'Planting begins',10),(60,'Crop growth on schedule',65),(15,'Harvest completed',100)]),(p2,[(25,'Seedlings planted',10),(7,'Healthy plant growth',35)])]:
            for n,(days,description,progress) in enumerate(updates,1):
                insert('INSERT INTO `PROGRESS_UPDATE` (`Project_ID`,`Update_No`,`Update_Date`,`Description`,`Progress_%`) VALUES (%s,%s,%s,%s,%s)', [project, n, time_ago(days), description, progress])
        insert('INSERT INTO `PROFIT_DISTRIBUTION` (`Investment_ID`,`Distribution_No`,`Profit_Amount`,`Distribution_Date`) VALUES (%s,%s,%s,%s)', [inv1, 1, 16000, time_ago(5)])
        insert('INSERT INTO `PROFIT_DISTRIBUTION` (`Investment_ID`,`Distribution_No`,`Profit_Amount`,`Distribution_Date`) VALUES (%s,%s,%s,%s)', [inv2, 1, 8000, time_ago(5)])
        insert('INSERT INTO `REVIEW` (`Reviewer_ID`,`Reviewed_User_ID`,`Investment_ID`,`Rating`,`Comment`,`Review_Date`) VALUES (%s,%s,%s,%s,%s,%s)', [iu1, fu1, inv1, 5, 'Clear updates and timely profit distribution.', time_ago(4)])
        insert('INSERT INTO `REVIEW` (`Reviewer_ID`,`Reviewed_User_ID`,`Investment_ID`,`Rating`,`Comment`,`Review_Date`) VALUES (%s,%s,%s,%s,%s,%s)', [fu1, iu1, inv1, 5, 'Reliable and supportive investor.', time_ago(3)])
        insert('INSERT INTO `WATCHLIST` (`Investor_ID`,`Project_ID`,`Added_Date`) VALUES (%s,%s,%s)', [i1, p3, time_ago(5)])
        insert('INSERT INTO `WATCHLIST` (`Investor_ID`,`Project_ID`,`Added_Date`) VALUES (%s,%s,%s)', [i2, p3, time_ago(2)])
        listing=insert('INSERT INTO `CROP_LISTING` (`Project_ID`,`Crop_Name`,`Price_Per_Kg`,`Available_Quantity`,`Listing_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s)', [p1, 'Potato', 50, 0, time_ago(15), 'Sold Out'])
        insert('INSERT INTO `CROP_LISTING` (`Project_ID`,`Crop_Name`,`Price_Per_Kg`,`Available_Quantity`,`Listing_Date`,`Status`) VALUES (%s,%s,%s,%s,%s,%s)', [p2, 'Spinach', 45, 200, time_ago(1), 'Available'])
        order1=insert('INSERT INTO `ORDER` (`Buyer_ID`,`Order_Date`,`Total_Amount`,`Status`) VALUES (%s,%s,%s,%s)', [b1, time_ago(14), 5000, 'Completed'])
        order2=insert('INSERT INTO `ORDER` (`Buyer_ID`,`Order_Date`,`Total_Amount`,`Status`) VALUES (%s,%s,%s,%s)', [b2, time_ago(13), 2500, 'Completed'])
        insert('INSERT INTO `ORDER_ITEM` (`Order_ID`,`Item_No`,`Listing_ID`,`Quantity`,`Unit_Price`) VALUES (%s,%s,%s,%s,%s)', [order1, 1, listing, 100, 50])
        insert('INSERT INTO `ORDER_ITEM` (`Order_ID`,`Item_No`,`Listing_ID`,`Quantity`,`Unit_Price`) VALUES (%s,%s,%s,%s,%s)', [order2, 1, listing, 50, 50])
        insert('INSERT INTO `SALE` (`Project_ID`,`Sale_No`,`Order_ID`,`Item_No`,`Sale_Date`,`Revenue_Amount`) VALUES (%s,%s,%s,%s,%s,%s)', [p1, 1, order1, 1, ago(14), 5000])
        insert('INSERT INTO `SALE` (`Project_ID`,`Sale_No`,`Order_ID`,`Item_No`,`Sale_Date`,`Revenue_Amount`) VALUES (%s,%s,%s,%s,%s,%s)', [p1, 2, order2, 1, ago(13), 2500])
        insert('INSERT INTO `SALE` (`Project_ID`,`Sale_No`,`Sale_Date`,`Revenue_Amount`) VALUES (%s,%s,%s,%s)', [p1, 3, ago(10), 132500])
        counts = [(table, one(f'SELECT COUNT(*) AS n FROM `{table}`')['n']) for table in TABLES]
        if any(count == 0 for _, count in counts):
            raise CommandError('Seed data did not cover every table; rolling back.')
        for table,count in counts:
            self.stdout.write(f'{table:22s} {count:3d} rows')
        self.stdout.write(self.style.SUCCESS(f'Seeded {sum(count for _,count in counts)} demo rows across all 24 tables.'))
        self.stdout.write('Demo accounts: farmer1, farmer2, investor1, investor2, buyer1, buyer2 @agrivest.test')
        self.stdout.write('Demo password: ' + DEMO_PASSWORD + ' (local development only)')
