import pymysql

try:
    conn = pymysql.connect(
        host='localhost',
        user='root',
        password='',
        database='spas_db'
    )
    cursor = conn.cursor()
    cursor.execute('SELECT 1')
    print("Database connection successful:", cursor.fetchone())
    cursor.close()
    conn.close()
except Exception as e:
    print(f"Database connection failed: {str(e)}")