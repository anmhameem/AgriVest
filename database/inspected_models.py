# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Agreement(models.Model):
    pk = models.CompositePrimaryKey('Negotiation_ID', 'Agreement_No')
    negotiation = models.OneToOneField('Negotiation', models.DO_NOTHING, db_column='Negotiation_ID')  # Field name made lowercase.
    agreement_no = models.PositiveIntegerField(db_column='Agreement_No')  # Field name made lowercase.
    investment_term = models.TextField(db_column='Investment_Term')  # Field name made lowercase.
    profit_share = models.DecimalField(db_column='Profit_Share', max_digits=5, decimal_places=2, db_comment='Percentage')  # Field name made lowercase.
    agreement_date = models.DateTimeField(db_column='Agreement_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'AGREEMENT'


class Buyer(models.Model):
    user = models.OneToOneField('User', models.DO_NOTHING, db_column='User_ID', primary_key=True)  # Field name made lowercase.
    buyer_type = models.CharField(db_column='Buyer_Type', max_length=50)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'BUYER'


class Conversation(models.Model):
    conversation_id = models.AutoField(db_column='Conversation_ID', primary_key=True)  # Field name made lowercase.
    farmer = models.ForeignKey('Farmer', models.DO_NOTHING, db_column='Farmer_ID')  # Field name made lowercase.
    investor = models.ForeignKey('Investor', models.DO_NOTHING, db_column='Investor_ID')  # Field name made lowercase.
    created_at = models.DateTimeField(db_column='Created_At')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'CONVERSATION'


class CropListing(models.Model):
    listing_id = models.AutoField(db_column='Listing_ID', primary_key=True)  # Field name made lowercase.
    project = models.ForeignKey('Project', models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    crop_name = models.CharField(db_column='Crop_Name', max_length=100)  # Field name made lowercase.
    price_per_kg = models.DecimalField(db_column='Price_Per_Kg', max_digits=15, decimal_places=2)  # Field name made lowercase.
    available_quantity = models.DecimalField(db_column='Available_Quantity', max_digits=12, decimal_places=3, db_comment='Kilograms')  # Field name made lowercase.
    listing_date = models.DateTimeField(db_column='Listing_Date')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'CROP_LISTING'


class Expense(models.Model):
    pk = models.CompositePrimaryKey('Project_ID', 'Expense_No')
    project = models.ForeignKey('Project', models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    expense_no = models.PositiveIntegerField(db_column='Expense_No')  # Field name made lowercase.
    category = models.CharField(db_column='Category', max_length=100)  # Field name made lowercase.
    amount = models.DecimalField(db_column='Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.
    expense_date = models.DateField(db_column='Expense_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'EXPENSE'


class Farmer(models.Model):
    user = models.OneToOneField('User', models.DO_NOTHING, db_column='User_ID', primary_key=True)  # Field name made lowercase.
    farming_experience = models.PositiveSmallIntegerField(db_column='Farming_Experience', db_comment='Years')  # Field name made lowercase.
    verification_status = models.CharField(db_column='Verification_Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'FARMER'


class FarmingRecord(models.Model):
    record_id = models.AutoField(db_column='Record_ID', primary_key=True)  # Field name made lowercase.
    farmer = models.ForeignKey(Farmer, models.DO_NOTHING, db_column='Farmer_ID')  # Field name made lowercase.
    crop = models.CharField(db_column='Crop', max_length=100)  # Field name made lowercase.
    season_year = models.CharField(db_column='Season_Year', max_length=40, db_comment='E.g. Winter 2026')  # Field name made lowercase.
    expenses = models.DecimalField(db_column='Expenses', max_digits=15, decimal_places=2)  # Field name made lowercase.
    revenue = models.DecimalField(db_column='Revenue', max_digits=15, decimal_places=2)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'FARMING_RECORD'


class Farmland(models.Model):
    land_id = models.AutoField(db_column='Land_ID', primary_key=True)  # Field name made lowercase.
    farmer = models.ForeignKey(Farmer, models.DO_NOTHING, db_column='Farmer_ID')  # Field name made lowercase.
    location = models.CharField(db_column='Location', max_length=255)  # Field name made lowercase.
    area = models.DecimalField(db_column='Area', max_digits=12, decimal_places=3, db_comment='Acres')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'FARMLAND'


class Investment(models.Model):
    investment_id = models.AutoField(db_column='Investment_ID', primary_key=True)  # Field name made lowercase.
    investor = models.ForeignKey('Investor', models.DO_NOTHING, db_column='Investor_ID')  # Field name made lowercase.
    project = models.ForeignKey('Project', models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    amount = models.DecimalField(db_column='Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.
    investment_date = models.DateTimeField(db_column='Investment_Date')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'INVESTMENT'


class Investor(models.Model):
    user = models.OneToOneField('User', models.DO_NOTHING, db_column='User_ID', primary_key=True)  # Field name made lowercase.
    occupation = models.CharField(db_column='Occupation', max_length=120, blank=True, null=True)  # Field name made lowercase.
    investment_preference = models.CharField(db_column='Investment_Preference', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'INVESTOR'


class Message(models.Model):
    pk = models.CompositePrimaryKey('Conversation_ID', 'Message_No')
    conversation = models.ForeignKey(Conversation, models.DO_NOTHING, db_column='Conversation_ID')  # Field name made lowercase.
    message_no = models.PositiveIntegerField(db_column='Message_No')  # Field name made lowercase.
    sender = models.ForeignKey('User', models.DO_NOTHING, db_column='Sender_ID')  # Field name made lowercase.
    message_text = models.TextField(db_column='Message_Text')  # Field name made lowercase.
    sent_at = models.DateTimeField(db_column='Sent_At')  # Field name made lowercase.
    read_status = models.IntegerField(db_column='Read_Status')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'MESSAGE'


class Negotiation(models.Model):
    negotiation_id = models.AutoField(db_column='Negotiation_ID', primary_key=True)  # Field name made lowercase.
    investor = models.ForeignKey(Investor, models.DO_NOTHING, db_column='Investor_ID')  # Field name made lowercase.
    project = models.ForeignKey('Project', models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    start_date = models.DateTimeField(db_column='Start_Date')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'NEGOTIATION'


class Offer(models.Model):
    pk = models.CompositePrimaryKey('Negotiation_ID', 'Offer_No')
    negotiation = models.ForeignKey(Negotiation, models.DO_NOTHING, db_column='Negotiation_ID')  # Field name made lowercase.
    offer_no = models.PositiveIntegerField(db_column='Offer_No')  # Field name made lowercase.
    investment_amount = models.DecimalField(db_column='Investment_Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.
    profit_share = models.DecimalField(db_column='Profit_Share', max_digits=5, decimal_places=2, db_comment='Percentage')  # Field name made lowercase.
    offer_date = models.DateTimeField(db_column='Offer_Date')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'OFFER'


class Order(models.Model):
    order_id = models.AutoField(db_column='Order_ID', primary_key=True)  # Field name made lowercase.
    buyer = models.ForeignKey(Buyer, models.DO_NOTHING, db_column='Buyer_ID')  # Field name made lowercase.
    order_date = models.DateTimeField(db_column='Order_Date')  # Field name made lowercase.
    total_amount = models.DecimalField(db_column='Total_Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'ORDER'


class OrderItem(models.Model):
    pk = models.CompositePrimaryKey('Order_ID', 'Item_No')
    order = models.ForeignKey(Order, models.DO_NOTHING, db_column='Order_ID')  # Field name made lowercase.
    item_no = models.PositiveIntegerField(db_column='Item_No')  # Field name made lowercase.
    listing = models.ForeignKey(CropListing, models.DO_NOTHING, db_column='Listing_ID')  # Field name made lowercase.
    quantity = models.DecimalField(db_column='Quantity', max_digits=12, decimal_places=3, db_comment='Kilograms')  # Field name made lowercase.
    unit_price = models.DecimalField(db_column='Unit_Price', max_digits=15, decimal_places=2, db_comment='Price per kg at purchase')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'ORDER_ITEM'


class ProfitDistribution(models.Model):
    pk = models.CompositePrimaryKey('Investment_ID', 'Distribution_No')
    investment = models.ForeignKey(Investment, models.DO_NOTHING, db_column='Investment_ID')  # Field name made lowercase.
    distribution_no = models.PositiveIntegerField(db_column='Distribution_No')  # Field name made lowercase.
    profit_amount = models.DecimalField(db_column='Profit_Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.
    distribution_date = models.DateTimeField(db_column='Distribution_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PROFIT_DISTRIBUTION'


class ProgressUpdate(models.Model):
    pk = models.CompositePrimaryKey('Project_ID', 'Update_No')
    project = models.ForeignKey('Project', models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    update_no = models.PositiveIntegerField(db_column='Update_No')  # Field name made lowercase.
    update_date = models.DateTimeField(db_column='Update_Date')  # Field name made lowercase.
    description = models.TextField(db_column='Description')  # Field name made lowercase.
    progress_field = models.DecimalField(db_column='Progress_%', max_digits=5, decimal_places=2)  # Field name made lowercase. Field renamed to remove unsuitable characters. Field renamed because it ended with '_'.

    class Meta:
        managed = False
        db_table = 'PROGRESS_UPDATE'


class Project(models.Model):
    project_id = models.AutoField(db_column='Project_ID', primary_key=True)  # Field name made lowercase.
    farmer = models.ForeignKey(Farmer, models.DO_NOTHING, db_column='Farmer_ID')  # Field name made lowercase.
    land = models.ForeignKey(Farmland, models.DO_NOTHING, db_column='Land_ID')  # Field name made lowercase.
    title = models.CharField(db_column='Title', max_length=180)  # Field name made lowercase.
    description = models.TextField(db_column='Description')  # Field name made lowercase.
    funding_target = models.DecimalField(db_column='Funding_Target', max_digits=15, decimal_places=2)  # Field name made lowercase.
    projected_profit = models.DecimalField(db_column='Projected_Profit', max_digits=15, decimal_places=2)  # Field name made lowercase.
    start_date = models.DateField(db_column='Start_Date')  # Field name made lowercase.
    end_date = models.DateField(db_column='End_Date')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=30)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PROJECT'


class ProjectImage(models.Model):
    pk = models.CompositePrimaryKey('Project_ID', 'Image_No')
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    image_no = models.PositiveIntegerField(db_column='Image_No')  # Field name made lowercase.
    image_url = models.CharField(db_column='Image_URL', max_length=2048)  # Field name made lowercase.
    caption = models.CharField(db_column='Caption', max_length=255, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'PROJECT_IMAGE'


class ResourceRequest(models.Model):
    pk = models.CompositePrimaryKey('Project_ID', 'Resource_No')
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    resource_no = models.PositiveIntegerField(db_column='Resource_No')  # Field name made lowercase.
    resource_type = models.CharField(db_column='Resource_Type', max_length=100)  # Field name made lowercase.
    quantity = models.DecimalField(db_column='Quantity', max_digits=12, decimal_places=3)  # Field name made lowercase.
    estimated_cost = models.DecimalField(db_column='Estimated_Cost', max_digits=15, decimal_places=2)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'RESOURCE_REQUEST'


class Review(models.Model):
    review_id = models.AutoField(db_column='Review_ID', primary_key=True)  # Field name made lowercase.
    reviewer = models.ForeignKey('User', models.DO_NOTHING, db_column='Reviewer_ID')  # Field name made lowercase.
    reviewed_user = models.ForeignKey('User', models.DO_NOTHING, db_column='Reviewed_User_ID', related_name='review_reviewed_user_set')  # Field name made lowercase.
    investment = models.ForeignKey(Investment, models.DO_NOTHING, db_column='Investment_ID')  # Field name made lowercase.
    rating = models.PositiveIntegerField(db_column='Rating')  # Field name made lowercase.
    comment = models.TextField(db_column='Comment', blank=True, null=True)  # Field name made lowercase.
    review_date = models.DateTimeField(db_column='Review_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'REVIEW'


class Sale(models.Model):
    pk = models.CompositePrimaryKey('Project_ID', 'Sale_No')
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    sale_no = models.PositiveIntegerField(db_column='Sale_No')  # Field name made lowercase.
    order = models.ForeignKey(OrderItem, models.DO_NOTHING, db_column='Order_ID', blank=True, null=True)  # Field name made lowercase.
    item_no = models.ForeignKey(OrderItem, models.DO_NOTHING, db_column='Item_No', to_field='Item_No', related_name='sale_item_no_set', blank=True, null=True)  # Field name made lowercase.
    sale_date = models.DateField(db_column='Sale_Date')  # Field name made lowercase.
    revenue_amount = models.DecimalField(db_column='Revenue_Amount', max_digits=15, decimal_places=2)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'SALE'
        unique_together = (('order', 'item_no'),)


class User(models.Model):
    user_id = models.AutoField(db_column='User_ID', primary_key=True)  # Field name made lowercase.
    name = models.CharField(db_column='Name', max_length=120)  # Field name made lowercase.
    email = models.CharField(db_column='Email', unique=True, max_length=254)  # Field name made lowercase.
    password_hash = models.CharField(db_column='Password_Hash', max_length=255)  # Field name made lowercase.
    phone = models.CharField(db_column='Phone', max_length=25)  # Field name made lowercase.
    address = models.CharField(db_column='Address', max_length=255, blank=True, null=True)  # Field name made lowercase.
    registration_date = models.DateTimeField(db_column='Registration_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'USER'


class Watchlist(models.Model):
    pk = models.CompositePrimaryKey('Investor_ID', 'Project_ID')
    investor = models.ForeignKey(Investor, models.DO_NOTHING, db_column='Investor_ID')  # Field name made lowercase.
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column='Project_ID')  # Field name made lowercase.
    added_date = models.DateTimeField(db_column='Added_Date')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'WATCHLIST'
