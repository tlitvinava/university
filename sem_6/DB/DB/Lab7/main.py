from import_data import import_all_data
from aggregations import get_monthly_revenue_by_category, market_basket_analysis, rfm_analysis
from materialized_views import (
    create_materialized_view,
    compare_aggregation_vs_precomputed,
    incremental_materialized_view_update
)
from transactions import (
    warehouse_inventory_workflow,
    concurrent_transaction_race_condition
)


def print_header(title):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def main():
    import_all_data()

    print_header("PART 1: AGGREGATION PIPELINES")

    print("\n1.1 Monthly Revenue by Category")
    get_monthly_revenue_by_category()

    print("\n1.2 Market Basket Analysis")
    market_basket_analysis()

    print("\n1.3 RFM Analysis")
    rfm_analysis()

    print_header("PART 2: MATERIALIZED VIEWS")

    print("\n2.1 Creating Materialized View with $merge")
    create_materialized_view()

    print("\n2.2 Comparing Live Aggregation vs Precomputed")
    compare_aggregation_vs_precomputed()

    print("\n2.3 Incremental Update with $merge")
    incremental_materialized_view_update()

    print_header("PART 3: BUSINESS PROCESS - Warehouse Transfer")
    warehouse_inventory_workflow()

    print_header("PART 4: ISOLATION LEVEL ANALYSIS")

    print("\n4.1 Concurrent Transaction Race Condition")
    concurrent_transaction_race_condition()

    # print("\n4.2 Write Conflict Prevention")
    # demonstrate_write_conflict_prevention()

if __name__ == '__main__':
    main()