import sqlite3

DATABASE = "investments.db"

def print_table(cursor, table_name):
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    print(f"\n===== {table_name.upper()} =====")
    for row in rows:
        print(dict(row))  # Convert sqlite3.Row to dict for easy reading

def main():
    # Connect to the database
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Makes results accessible by column name
    cursor = conn.cursor()

    # Print all tables
    print_table(cursor, "users")
    print_table(cursor, "investors")
    print_table(cursor, "transactions")

    conn.close()

if __name__ == "__main__":
    main()
