// =============================================================================
// Power Query M Scripts for Sales Performance Dashboard
// Option A: Load Verified Star Schema CSVs (from Python Cleaning Pipeline)
// Option B: Connect Directly to Oracle Database Star Schema Views / Tables
// =============================================================================

// --- Parameter: pProcessedFolder (Update in Power BI Desktop -> Edit Parameters) ---
let
    pProcessedFolder = "C:\Users\shaur\.gemini\antigravity\scratch\sales-performance-dashboard\data\processed" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
in
    pProcessedFolder

// --- Option A1: fact_sales (CSV Star Schema) ---
let
    Source = Csv.Document(File.Contents(pProcessedFolder & "\fact_sales.csv"), [Delimiter=",", Columns=23, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_key", Int64.Type},
        {"transaction_id", type text},
        {"order_date_key", Int64.Type},
        {"delivery_date_key", Int64.Type},
        {"customer_key", Int64.Type},
        {"product_key", Int64.Type},
        {"geo_key", Int64.Type},
        {"channel_key", Int64.Type},
        {"quantity", Int64.Type},
        {"unit_price", type number},
        {"discount", type number},
        {"gross_sales", type number},
        {"discount_amount", type number},
        {"sales", type number},
        {"cost", type number},
        {"profit", type number},
        {"profit_margin_pct", type number},
        {"delivery_days", Int64.Type},
        {"customer_rating", type number},
        {"satisfaction_level", type text},
        {"is_returned", Int64.Type},
        {"is_loss_order", Int64.Type},
        {"is_delivery_anomaly", Int64.Type}
    })
in
    Typed

// --- Option B: Oracle Database Direct Connector (Replace Server/Service & Schema) ---
// let
//     OracleSource = Oracle.Database("localhost:1521/ORCLPDB1", [HierarchicalNavigation=true]),
//     SchemaNav = OracleSource{[Schema="RETAIL_DW"]}[Data],
//     FactSales = SchemaNav{[Name="FACT_SALES"]}[Data]
// in
//     FactSales
