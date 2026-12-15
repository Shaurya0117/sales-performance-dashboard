# Kimball Star Schema Architecture Diagram

Visual render available at [star_schema_diagram.png](../outputs/figures/star_schema_diagram.png).

## Entity-Relationship Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "order_date_key / delivery_date_key"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_GEOGRAPHY ||--o{ FACT_SALES : "geo_key"
    DIM_CHANNEL_SEGMENT ||--o{ FACT_SALES : "channel_key"

    FACT_SALES {
        number sales_key PK
        varchar2 transaction_id UK
        number order_date_key FK
        number delivery_date_key FK
        number customer_key FK
        number product_key FK
        number geo_key FK
        number channel_key FK
        number quantity
        number unit_price
        number discount
        number gross_sales
        number discount_amount
        number sales
        number cost
        number profit
        number profit_margin_pct
        number delivery_days
        number customer_rating
        varchar2 satisfaction_level
        number is_returned
        number is_loss_order
        number is_delivery_anomaly
    }

    DIM_DATE {
        number date_key PK
        date full_date
        number year_num
        number quarter_num
        varchar2 quarter_label
        number month_num
        varchar2 month_name
        char year_month
        varchar2 day_of_week
        number is_weekend
    }

    DIM_CUSTOMER {
        number customer_key PK
        varchar2 customer_id UK
        varchar2 gender
        number age
        varchar2 age_band
        number income
        varchar2 income_tier
    }

    DIM_PRODUCT {
        number product_key PK
        varchar2 product_name
        varchar2 product_category
    }

    DIM_GEOGRAPHY {
        number geo_key PK
        varchar2 region
        varchar2 state
        varchar2 city
    }

    DIM_CHANNEL_SEGMENT {
        number channel_key PK
        varchar2 customer_segment
        varchar2 payment_method
        varchar2 delivery_mode
    }

    ETL_QUARANTINE_LOG {
        number quarantine_id PK
        varchar2 transaction_id
        varchar2 customer_id
        varchar2 product
        varchar2 raw_sales_txt
        varchar2 quarantine_reason
    }
```

## Modeling Design Rationale

1. **Separating `DIM_CHANNEL_SEGMENT` Prevents Customer Fan-Out:** Profiling `retail_customer_sales_dataset.csv` revealed that **1,296 customers** appear across multiple `Customer_Segment` classifications (`Consumer`, `Corporate`, `Home Office`). Moving `Customer_Segment` alongside `Payment_Method` and `Delivery_Mode` into `DIM_CHANNEL_SEGMENT` keeps `DIM_CUSTOMER` strictly `1:1` on `Customer_ID` (`1,576` unique profiles) with **zero join inflation** (`7,000` clean transactions = `7,000` fact rows).
2. **Role-Playing `DIM_DATE`:** `ORDER_DATE_KEY` drives active monthly trend analysis, while `DELIVERY_DATE_KEY` remains an inactive role-playing relationship supporting fulfillment SLA metrics (`DELIVERY_DAYS`).
3. **Quarantine Governance (`ETL_QUARANTINE_LOG`):** Isolates the `84` duplicate transactions (`61` exact + `23` format-variant duplicates) so raw-to-fact accounting reconciles cleanly (`₹77,519,271.09 - ₹788,081.82 = ₹76,731,189.27`).
