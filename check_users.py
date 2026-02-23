import sqlite3
conn = sqlite3.connect('test.db')
cursor = conn.cursor()
cursor.execute('SELECT id, username, is_platform_admin FROM users')
print("All users:")
for row in cursor.fetchall():
    print(row)
conn.close()
