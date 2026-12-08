-- =============================================================================
-- Oracle SQL*Loader Control File: Ingest raw Kaggle Superstore CSV
-- Usage: sqlldr userid=user/pass@db control=02_superstore_stg.ctl log=stg_load.log
-- =============================================================================
OPTIONS (SKIP=1, ERRORS=1000, DIRECT=FALSE)
LOAD DATA
CHARACTERSET WE8MSWIN1252
INFILE '../../data/raw/kaggle_superstore.csv'
BADFILE 'stg_superstore_bad.bad'
DISCARDFILE 'stg_superstore_discard.dsc'
TRUNCATE INTO TABLE STG_SUPERSTORE_RAW
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    ROW_ID        CHAR(30)  "TRIM(:ROW_ID)",
    ORDER_ID      CHAR(40)  "TRIM(:ORDER_ID)",
    ORDER_DATE    CHAR(40)  "TRIM(:ORDER_DATE)",
    SHIP_DATE     CHAR(40)  "TRIM(:SHIP_DATE)",
    SHIP_MODE     CHAR(60)  "TRIM(:SHIP_MODE)",
    CUSTOMER_ID   CHAR(40)  "TRIM(:CUSTOMER_ID)",
    CUSTOMER_NAME CHAR(120) "TRIM(:CUSTOMER_NAME)",
    SEGMENT       CHAR(60)  "TRIM(:SEGMENT)",
    COUNTRY       CHAR(80)  "TRIM(:COUNTRY)",
    CITY          CHAR(100) "TRIM(:CITY)",
    STATE         CHAR(80)  "TRIM(:STATE)",
    POSTAL_CODE   CHAR(30)  "LPAD(REGEXP_REPLACE(TRIM(:POSTAL_CODE), '\\.0$', ''), 5, '0')",
    REGION        CHAR(40)  "INITCAP(TRIM(:REGION))",
    PRODUCT_ID    CHAR(50)  "TRIM(:PRODUCT_ID)",
    CATEGORY      CHAR(80)  "INITCAP(TRIM(:CATEGORY))",
    SUB_CATEGORY  CHAR(80)  "TRIM(:SUB_CATEGORY)",
    PRODUCT_NAME  CHAR(300) "TRIM(:PRODUCT_NAME)",
    SALES_TXT     CHAR(50)  "TRIM(:SALES_TXT)",
    QUANTITY_TXT  CHAR(30)  "TRIM(:QUANTITY_TXT)",
    DISCOUNT_TXT  CHAR(30)  "TRIM(:DISCOUNT_TXT)",
    PROFIT_TXT    CHAR(50)  "TRIM(:PROFIT_TXT)"
)
