

CREATE DATABASE IF NOT EXISTS `AgriVest`
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `AgriVest`;


CREATE TABLE `USER` (
    `User_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Name` VARCHAR(120) NOT NULL,
    `Email` VARCHAR(254) NOT NULL,
    `Password_Hash` VARCHAR(255) NOT NULL,
    `Phone` VARCHAR(25) NOT NULL,
    `Address` VARCHAR(255) NULL,
    `Registration_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`User_ID`),
    CONSTRAINT `uq_user_email` UNIQUE (`Email`)
) ENGINE=InnoDB;

CREATE TABLE `FARMER` (
    `User_ID` INT UNSIGNED NOT NULL,
    `Farming_Experience` SMALLINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'Years',
    `Verification_Status` VARCHAR(30) NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (`User_ID`),
    CONSTRAINT `fk_farmer_user` FOREIGN KEY (`User_ID`) REFERENCES `USER` (`User_ID`)
) ENGINE=InnoDB;

CREATE TABLE `INVESTOR` (
    `User_ID` INT UNSIGNED NOT NULL,
    `Occupation` VARCHAR(120) NULL,
    `Investment_Preference` VARCHAR(255) NULL,
    PRIMARY KEY (`User_ID`),
    CONSTRAINT `fk_investor_user` FOREIGN KEY (`User_ID`) REFERENCES `USER` (`User_ID`)
) ENGINE=InnoDB;

CREATE TABLE `BUYER` (
    `User_ID` INT UNSIGNED NOT NULL,
    `Buyer_Type` VARCHAR(50) NOT NULL,
    PRIMARY KEY (`User_ID`),
    CONSTRAINT `fk_buyer_user` FOREIGN KEY (`User_ID`) REFERENCES `USER` (`User_ID`)
) ENGINE=InnoDB;

-- 02. F1: Agricultural projects and resource requests
CREATE TABLE `FARMLAND` (
    `Land_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Farmer_ID` INT UNSIGNED NOT NULL,
    `Location` VARCHAR(255) NOT NULL,
    `Area` DECIMAL(12,3) NOT NULL COMMENT 'Acres',
    PRIMARY KEY (`Land_ID`),
    CONSTRAINT `fk_farmland_farmer` FOREIGN KEY (`Farmer_ID`) REFERENCES `FARMER` (`User_ID`),
    CONSTRAINT `ck_farmland_area` CHECK (`Area` > 0)
) ENGINE=InnoDB;

CREATE TABLE `PROJECT` (
    `Project_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Farmer_ID` INT UNSIGNED NOT NULL,
    `Land_ID` INT UNSIGNED NOT NULL,
    `Title` VARCHAR(180) NOT NULL,
    `Description` TEXT NOT NULL,
    `Funding_Target` DECIMAL(15,2) NOT NULL,
    `Projected_Profit` DECIMAL(15,2) NOT NULL,
    `Start_Date` DATE NOT NULL,
    `End_Date` DATE NOT NULL,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Seeking Funding',
    PRIMARY KEY (`Project_ID`),
    CONSTRAINT `fk_project_farmer` FOREIGN KEY (`Farmer_ID`) REFERENCES `FARMER` (`User_ID`),
    CONSTRAINT `fk_project_land` FOREIGN KEY (`Land_ID`) REFERENCES `FARMLAND` (`Land_ID`),
    CONSTRAINT `ck_project_target` CHECK (`Funding_Target` > 0),
    CONSTRAINT `ck_project_dates` CHECK (`End_Date` >= `Start_Date`)
) ENGINE=InnoDB;

CREATE TABLE `RESOURCE_REQUEST` (
    `Project_ID` INT UNSIGNED NOT NULL,
    `Resource_No` INT UNSIGNED NOT NULL,
    `Resource_Type` VARCHAR(100) NOT NULL,
    `Quantity` DECIMAL(12,3) NOT NULL,
    `Estimated_Cost` DECIMAL(15,2) NOT NULL,
    PRIMARY KEY (`Project_ID`, `Resource_No`),
    CONSTRAINT `fk_resource_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_resource_no` CHECK (`Resource_No` > 0),
    CONSTRAINT `ck_resource_quantity` CHECK (`Quantity` > 0),
    CONSTRAINT `ck_resource_cost` CHECK (`Estimated_Cost` >= 0)
) ENGINE=InnoDB;

CREATE TABLE `PROJECT_IMAGE` (
    `Project_ID` INT UNSIGNED NOT NULL,
    `Image_No` INT UNSIGNED NOT NULL,
    `Image_URL` VARCHAR(2048) NOT NULL,
    `Caption` VARCHAR(255) NULL,
    PRIMARY KEY (`Project_ID`, `Image_No`),
    CONSTRAINT `fk_image_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_image_no` CHECK (`Image_No` > 0)
) ENGINE=InnoDB;

-- 03. F2: Shared investment and crowdfunding
CREATE TABLE `INVESTMENT` (
    `Investment_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Investor_ID` INT UNSIGNED NOT NULL,
    `Project_ID` INT UNSIGNED NOT NULL,
    `Amount` DECIMAL(15,2) NOT NULL,
    `Investment_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (`Investment_ID`),
    CONSTRAINT `fk_investment_investor` FOREIGN KEY (`Investor_ID`) REFERENCES `INVESTOR` (`User_ID`),
    CONSTRAINT `fk_investment_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_investment_amount` CHECK (`Amount` > 0)
) ENGINE=InnoDB;

-- 04. F3: Negotiation, offer and agreement
CREATE TABLE `NEGOTIATION` (
    `Negotiation_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Investor_ID` INT UNSIGNED NOT NULL,
    `Project_ID` INT UNSIGNED NOT NULL,
    `Start_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Open',
    PRIMARY KEY (`Negotiation_ID`),
    CONSTRAINT `fk_negotiation_investor` FOREIGN KEY (`Investor_ID`) REFERENCES `INVESTOR` (`User_ID`),
    CONSTRAINT `fk_negotiation_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`)
) ENGINE=InnoDB;

CREATE TABLE `OFFER` (
    `Negotiation_ID` INT UNSIGNED NOT NULL,
    `Offer_No` INT UNSIGNED NOT NULL,
    `Investment_Amount` DECIMAL(15,2) NOT NULL,
    `Profit_Share` DECIMAL(5,2) NOT NULL COMMENT 'Percentage',
    `Offer_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (`Negotiation_ID`, `Offer_No`),
    CONSTRAINT `fk_offer_negotiation` FOREIGN KEY (`Negotiation_ID`) REFERENCES `NEGOTIATION` (`Negotiation_ID`),
    CONSTRAINT `ck_offer_no` CHECK (`Offer_No` > 0),
    CONSTRAINT `ck_offer_amount` CHECK (`Investment_Amount` > 0),
    CONSTRAINT `ck_offer_share` CHECK (`Profit_Share` BETWEEN 0 AND 100)
) ENGINE=InnoDB;

CREATE TABLE `AGREEMENT` (
    `Negotiation_ID` INT UNSIGNED NOT NULL,
    `Agreement_No` INT UNSIGNED NOT NULL,
    `Investment_Term` TEXT NOT NULL,
    `Profit_Share` DECIMAL(5,2) NOT NULL COMMENT 'Percentage',
    `Agreement_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`Negotiation_ID`, `Agreement_No`),
    CONSTRAINT `uq_agreement_negotiation` UNIQUE (`Negotiation_ID`),
    CONSTRAINT `fk_agreement_negotiation` FOREIGN KEY (`Negotiation_ID`) REFERENCES `NEGOTIATION` (`Negotiation_ID`),
    CONSTRAINT `ck_agreement_no` CHECK (`Agreement_No` > 0),
    CONSTRAINT `ck_agreement_share` CHECK (`Profit_Share` BETWEEN 0 AND 100)
) ENGINE=InnoDB;

-- 05. F4: Farmer-investor communication
CREATE TABLE `CONVERSATION` (
    `Conversation_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Farmer_ID` INT UNSIGNED NOT NULL,
    `Investor_ID` INT UNSIGNED NOT NULL,
    `Created_At` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`Conversation_ID`),
    CONSTRAINT `fk_conversation_farmer` FOREIGN KEY (`Farmer_ID`) REFERENCES `FARMER` (`User_ID`),
    CONSTRAINT `fk_conversation_investor` FOREIGN KEY (`Investor_ID`) REFERENCES `INVESTOR` (`User_ID`)
) ENGINE=InnoDB;

CREATE TABLE `MESSAGE` (
    `Conversation_ID` INT UNSIGNED NOT NULL,
    `Message_No` INT UNSIGNED NOT NULL,
    `Sender_ID` INT UNSIGNED NOT NULL,
    `Message_Text` TEXT NOT NULL,
    `Sent_At` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Read_Status` BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (`Conversation_ID`, `Message_No`),
    CONSTRAINT `fk_message_conversation` FOREIGN KEY (`Conversation_ID`) REFERENCES `CONVERSATION` (`Conversation_ID`),
    CONSTRAINT `fk_message_sender` FOREIGN KEY (`Sender_ID`) REFERENCES `USER` (`User_ID`),
    CONSTRAINT `ck_message_no` CHECK (`Message_No` > 0),
    CONSTRAINT `ck_message_read` CHECK (`Read_Status` IN (0, 1))
) ENGINE=InnoDB;

-- 06. F5: Farm management and historical records
-- Profit in FARMING_RECORD is derived as Revenue - Expenses.
CREATE TABLE `FARMING_RECORD` (
    `Record_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Farmer_ID` INT UNSIGNED NOT NULL,
    `Crop` VARCHAR(100) NOT NULL,
    `Season_Year` VARCHAR(40) NOT NULL COMMENT 'E.g. Winter 2026',
    `Expenses` DECIMAL(15,2) NOT NULL,
    `Revenue` DECIMAL(15,2) NOT NULL,
    PRIMARY KEY (`Record_ID`),
    CONSTRAINT `fk_record_farmer` FOREIGN KEY (`Farmer_ID`) REFERENCES `FARMER` (`User_ID`),
    CONSTRAINT `ck_record_expenses` CHECK (`Expenses` >= 0),
    CONSTRAINT `ck_record_revenue` CHECK (`Revenue` >= 0)
) ENGINE=InnoDB;

CREATE TABLE `EXPENSE` (
    `Project_ID` INT UNSIGNED NOT NULL,
    `Expense_No` INT UNSIGNED NOT NULL,
    `Category` VARCHAR(100) NOT NULL,
    `Amount` DECIMAL(15,2) NOT NULL,
    `Expense_Date` DATE NOT NULL,
    PRIMARY KEY (`Project_ID`, `Expense_No`),
    CONSTRAINT `fk_expense_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_expense_no` CHECK (`Expense_No` > 0),
    CONSTRAINT `ck_expense_amount` CHECK (`Amount` > 0)
) ENGINE=InnoDB;

CREATE TABLE `PROGRESS_UPDATE` (
    `Project_ID` INT UNSIGNED NOT NULL,
    `Update_No` INT UNSIGNED NOT NULL,
    `Update_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Description` TEXT NOT NULL,
    `Progress_%` DECIMAL(5,2) NOT NULL,
    PRIMARY KEY (`Project_ID`, `Update_No`),
    CONSTRAINT `fk_progress_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_progress_no` CHECK (`Update_No` > 0),
    CONSTRAINT `ck_progress_pct` CHECK (`Progress_%` BETWEEN 0 AND 100)
) ENGINE=InnoDB;

-- 07. F6: Profit distributions and investment portfolio
CREATE TABLE `PROFIT_DISTRIBUTION` (
    `Investment_ID` INT UNSIGNED NOT NULL,
    `Distribution_No` INT UNSIGNED NOT NULL,
    `Profit_Amount` DECIMAL(15,2) NOT NULL,
    `Distribution_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`Investment_ID`, `Distribution_No`),
    CONSTRAINT `fk_distribution_investment` FOREIGN KEY (`Investment_ID`) REFERENCES `INVESTMENT` (`Investment_ID`),
    CONSTRAINT `ck_distribution_no` CHECK (`Distribution_No` > 0),
    CONSTRAINT `ck_distribution_amount` CHECK (`Profit_Amount` > 0)
) ENGINE=InnoDB;

-- 08. F7: Ratings and reviews
CREATE TABLE `REVIEW` (
    `Review_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Reviewer_ID` INT UNSIGNED NOT NULL,
    `Reviewed_User_ID` INT UNSIGNED NOT NULL,
    `Investment_ID` INT UNSIGNED NOT NULL,
    `Rating` TINYINT UNSIGNED NOT NULL,
    `Comment` TEXT NULL,
    `Review_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`Review_ID`),
    CONSTRAINT `fk_review_author` FOREIGN KEY (`Reviewer_ID`) REFERENCES `USER` (`User_ID`),
    CONSTRAINT `fk_review_recipient` FOREIGN KEY (`Reviewed_User_ID`) REFERENCES `USER` (`User_ID`),
    CONSTRAINT `fk_review_investment` FOREIGN KEY (`Investment_ID`) REFERENCES `INVESTMENT` (`Investment_ID`),
    CONSTRAINT `ck_review_rating` CHECK (`Rating` BETWEEN 1 AND 5),
    CONSTRAINT `ck_review_distinct` CHECK (`Reviewer_ID` <> `Reviewed_User_ID`)
) ENGINE=InnoDB;

-- 09. F8: Project discovery and watchlist (M:N)
CREATE TABLE `WATCHLIST` (
    `Investor_ID` INT UNSIGNED NOT NULL,
    `Project_ID` INT UNSIGNED NOT NULL,
    `Added_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`Investor_ID`, `Project_ID`),
    CONSTRAINT `fk_watchlist_investor` FOREIGN KEY (`Investor_ID`) REFERENCES `INVESTOR` (`User_ID`),
    CONSTRAINT `fk_watchlist_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`)
) ENGINE=InnoDB;

-- 10. F9: Crop marketplace and orders
CREATE TABLE `CROP_LISTING` (
    `Listing_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Project_ID` INT UNSIGNED NOT NULL,
    `Crop_Name` VARCHAR(100) NOT NULL,
    `Price_Per_Kg` DECIMAL(15,2) NOT NULL,
    `Available_Quantity` DECIMAL(12,3) NOT NULL COMMENT 'Kilograms',
    `Listing_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Available',
    PRIMARY KEY (`Listing_ID`),
    CONSTRAINT `fk_listing_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `ck_listing_price` CHECK (`Price_Per_Kg` > 0),
    CONSTRAINT `ck_listing_quantity` CHECK (`Available_Quantity` >= 0)
) ENGINE=InnoDB;

-- ORDER is a reserved word; always use backticks around the name.
CREATE TABLE `ORDER` (
    `Order_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Buyer_ID` INT UNSIGNED NOT NULL,
    `Order_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `Total_Amount` DECIMAL(15,2) NOT NULL DEFAULT 0,
    `Status` VARCHAR(30) NOT NULL DEFAULT 'Pending',
    PRIMARY KEY (`Order_ID`),
    CONSTRAINT `fk_order_buyer` FOREIGN KEY (`Buyer_ID`) REFERENCES `BUYER` (`User_ID`),
    CONSTRAINT `ck_order_total` CHECK (`Total_Amount` >= 0)
) ENGINE=InnoDB;

CREATE TABLE `ORDER_ITEM` (
    `Order_ID` INT UNSIGNED NOT NULL,
    `Item_No` INT UNSIGNED NOT NULL,
    `Listing_ID` INT UNSIGNED NOT NULL,
    `Quantity` DECIMAL(12,3) NOT NULL COMMENT 'Kilograms',
    `Unit_Price` DECIMAL(15,2) NOT NULL COMMENT 'Price per kg at purchase',
    PRIMARY KEY (`Order_ID`, `Item_No`),
    CONSTRAINT `fk_item_order` FOREIGN KEY (`Order_ID`) REFERENCES `ORDER` (`Order_ID`),
    CONSTRAINT `fk_item_listing` FOREIGN KEY (`Listing_ID`) REFERENCES `CROP_LISTING` (`Listing_ID`),
    CONSTRAINT `ck_item_no` CHECK (`Item_No` > 0),
    CONSTRAINT `ck_item_quantity` CHECK (`Quantity` > 0),
    CONSTRAINT `ck_item_price` CHECK (`Unit_Price` > 0)
) ENGINE=InnoDB;

-- F5/F6/F9: sales revenue; optional marketplace item reference.
-- A single composite FK implements both arrows from the diagram.
-- The UNIQUE pair prevents recording the same order item twice.
CREATE TABLE `SALE` (
    `Project_ID` INT UNSIGNED NOT NULL,
    `Sale_No` INT UNSIGNED NOT NULL,
    `Order_ID` INT UNSIGNED NULL,
    `Item_No` INT UNSIGNED NULL,
    `Sale_Date` DATE NOT NULL,
    `Revenue_Amount` DECIMAL(15,2) NOT NULL,
    PRIMARY KEY (`Project_ID`, `Sale_No`),
    CONSTRAINT `uq_sale_order_item` UNIQUE (`Order_ID`, `Item_No`),
    CONSTRAINT `fk_sale_project` FOREIGN KEY (`Project_ID`) REFERENCES `PROJECT` (`Project_ID`),
    CONSTRAINT `fk_sale_order_item` FOREIGN KEY (`Order_ID`, `Item_No`) REFERENCES `ORDER_ITEM` (`Order_ID`, `Item_No`),
    CONSTRAINT `ck_sale_item_pair` CHECK ((`Order_ID` IS NULL AND `Item_No` IS NULL) OR (`Order_ID` IS NOT NULL AND `Item_No` IS NOT NULL)),
    CONSTRAINT `ck_sale_no` CHECK (`Sale_No` > 0),
    CONSTRAINT `ck_sale_revenue` CHECK (`Revenue_Amount` > 0)
) ENGINE=InnoDB;

-- ============================================================
-- Implementation notes (not additional tables)
-- The schema is intentionally faithful to the approved diagram.
-- Cross-row and cross-table business rules require application
-- transactions or additional triggers/procedures, for example:
--   * Exactly one role per USER, with all registration writes atomic.
--   * PROJECT.Farmer_ID must match the FARMLAND's Farmer_ID.
--   * Confirmed contributions must not exceed Funding_Target.
--   * Only conversation participants can send its messages.
--   * Reviews must involve participants of a completed investment.
--   * Inventory and order totals must be updated atomically;
--     SALE.Project_ID must match the order item's listing project.
--   * Distributions must follow the agreed terms and actual profit.
-- The approved schema has no direct AGREEMENT-to-INVESTMENT FK,
-- no sender column in OFFER, and no PROJECT FK in CONVERSATION.
-- Those are retained as-is; explicit links would require a schema
-- revision if needed for unambiguous tracking during implementation.
-- Deletion/update of referenced parent IDs uses default RESTRICT
-- behavior to protect financial and historical records.
-- ============================================================

SHOW TABLES;
