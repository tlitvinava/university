from import_data import import_all_data
from integrity import verify_all_integrity
from queries import get_user_orders, get_order_with_details, get_top_products_by_revenue
from performance import run_performance_comparison, create_indexes, drop_indexes

def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def main():
    print_header("PART 1: DATA IMPORT FROM CSV")
    import_all_data()

    print_header("PART 2: DATA INTEGRITY CHECKS")
    verify_all_integrity()

    print_header("PART 3: SQL-LIKE QUERIES")
    print("\n3.1 get_user_orders(1) - All orders for user_id=1")
    get_user_orders(1)

    print("\n3.2 get_order_with_details(1) - Full order details")
    get_order_with_details(1)

    print("\n3.3 get_top_products_by_revenue(5) - Top 5 products")
    get_top_products_by_revenue(5)

    print_header("PART 4: PERFORMANCE BENCHMARK")
    run_performance_comparison()

if __name__ == '__main__':
    main()