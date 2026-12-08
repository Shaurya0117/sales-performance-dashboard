# Kimball Star Schema Architecture Diagram

Visual render available at [star_schema_diagram.png](../outputs/figures/star_schema_diagram.png).

## Entity-Relationship Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "order_date_key / ship_date_key"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_GEOGRAPHY ||--o{ FACT_SALES : "geo_key"
    DIM_SHIP_MODE ||--o{ FACT_SALES : "ship_mode_key"

    FACT_SALES {
        number sales_key PK
        number source_row_id
        varchar2 order_id
        number order_date_key FK
        number ship_date_key FK
        number customer_key FK
        number product_key FK
        number geo_key FK
        number ship_mode_key FK
        number sales
        number quantity
        number discount
        number profit
        number ship_days
        number is_loss_order
        number profit_margin_pct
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
        varchar2 customer_name
        varchar2 segment
    }

    DIM_PRODUCT {
        number product_key PK
        varchar2 product_id
        varchar2 product_name
        varchar2 category
        varchar2 sub_category
    }

    DIM_GEOGRAPHY {
        number geo_key PK
        varchar2 country
        varchar2 region
        varchar2 state
        varchar2 city
        varchar2 postal_code
    }

    DIM_SHIP_MODE {
        number ship_mode_key PK
        varchar2 ship_mode UK
        varchar2 sales_channel
        varchar2 sla_window
    }

    ETL_QUARANTINE_LOG {
        number quarantine_id PK
        varchar2 source_row_id
        varchar2 order_id
        varchar2 product_id
        varchar2 raw_sales_txt
        varchar2 raw_profit_txt
        varchar2 quarantine_reason
    }
```

## Modeling Design Rationale

1. **Surrogate `PRODUCT_KEY` Prevents Fan-Out Joins:** In the raw Kaggle Sample Superstore dataset, **32 `Product ID` values** map to 2 different `Product Name` strings (1,862 IDs vs 1,894 unique `(Product ID, Product Name, Category, Sub-Category)` combinations). Using a surrogate `PRODUCT_KEY` over that 4-column composite natural key eliminates `ORA-00001` unique-key failures and guarantees zero join inflation during `FACT_SALES` aggregation.
2. **Surrogate `GEO_KEY` Handles Multi-City Postal Codes:** Using `(Country, Region, State, City, Postal Code)` ensures `1:N` integrity even where postal codes span municipal boundaries and supports clean `Region -> State -> City` BI drill-down.
3. **Role-Playing `DIM_DATE`:** `ORDER_DATE_KEY` drives the active relationship in Power BI and SQL time-series views, while `SHIP_DATE_KEY` serves as an inactive role-playing relationship for shipping SLA analysis (`SHIP_DAYS`).
