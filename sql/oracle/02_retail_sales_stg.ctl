-- =============================================================================
-- Oracle SQL*Loader Control File: Ingest raw retail_customer_sales_dataset.csv
-- Usage: sqlldr userid=user/pass@db control=02_retail_sales_stg.ctl log=stg_load.log
-- =============================================================================
OPTIONS (SKIP=1, ERRORS=500, DIRECT=FALSE)
LOAD DATA
CHARACTERSET AL32UTF8
INFILE '../../data/raw/retail_customer_sales_dataset.csv'
BADFILE 'stg_retail_bad.bad'
DISCARDFILE 'stg_retail_discard.dsc'
TRUNCATE INTO TABLE STG_RETAIL_SALES_RAW
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    TRANSACTION_ID      CHAR(30)  "TRIM(:TRANSACTION_ID)",
    CUSTOMER_ID         CHAR(30)  "TRIM(:CUSTOMER_ID)",
    ORDER_DATE          CHAR(40)  "TRIM(:ORDER_DATE)",
    DELIVERY_DATE       CHAR(40)  "TRIM(:DELIVERY_DATE)",
    AGE_TXT             CHAR(30)  "TRIM(:AGE_TXT)",
    GENDER              CHAR(30)  "TRIM(:GENDER)",
    INCOME_TXT          CHAR(40)  "TRIM(:INCOME_TXT)",
    REGION              CHAR(40)  "TRIM(:REGION)",
    STATE               CHAR(60)  "TRIM(:STATE)",
    CITY                CHAR(80)  "TRIM(:CITY)",
    CUSTOMER_SEGMENT    CHAR(40)  "TRIM(:CUSTOMER_SEGMENT)",
    PRODUCT_CATEGORY    CHAR(60)  "TRIM(:PRODUCT_CATEGORY)",
    PRODUCT             CHAR(120) "TRIM(:PRODUCT)",
    QUANTITY_TXT        CHAR(30)  "TRIM(:QUANTITY_TXT)",
    UNIT_PRICE_TXT      CHAR(40)  "TRIM(:UNIT_PRICE_TXT)",
    DISCOUNT_TXT        CHAR(30)  "TRIM(:DISCOUNT_TXT)",
    SALES_TXT           CHAR(40)  "TRIM(:SALES_TXT)",
    COST_TXT            CHAR(40)  "TRIM(:COST_TXT)",
    PROFIT_TXT          CHAR(40)  "TRIM(:PROFIT_TXT)",
    PAYMENT_METHOD      CHAR(40)  "TRIM(:PAYMENT_METHOD)",
    DELIVERY_MODE       CHAR(30)  "TRIM(:DELIVERY_MODE)",
    CUSTOMER_RATING_TXT CHAR(20)  "TRIM(:CUSTOMER_RATING_TXT)",
    SATISFACTION_LEVEL  CHAR(30)  "TRIM(:SATISFACTION_LEVEL)",
    RETURNED            CHAR(15)  "TRIM(:RETURNED)"
)
