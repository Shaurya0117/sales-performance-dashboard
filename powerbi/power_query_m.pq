// =============================================================================
// Power Query M Scripts for Sales Performance Dashboard
// Option A: Load Verified Star Schema CSVs (from Python Cleaning Pipeline)
// Option B: Connect Directly to Oracle Database Star Schema Views / Tables
// =============================================================================

// --- Parameter: pDataFolder (Update in Power BI Desktop -> Edit Parameters) ---
let
    pDataFolder = "C:\Users\shaur\.gemini\antigravity\scratch\sales-performance-dashboard\data\processed" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
in
    pDataFolder

// --- Option A1: fact_sales (CSV Star Schema) ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_sales.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_key", Int64.Type},
        {"source_row_id", Int64.Type},
        {"order_id", type text},
        {"order_date_key", Int64.Type},
        {"ship_date_key", Int64.Type},
        {"customer_key", Int64.Type},
        {"product_key", Int64.Type},
        {"geo_key", Int64.Type},
        {"ship_mode_key", Int64.Type},
        {"sales", type number},
        {"quantity", Int64.Type},
        {"discount", type number},
        {"profit", type number},
        {"ship_days", Int64.Type},
        {"is_loss_order", Int64.Type},
        {"profit_margin_pct", type number}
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
