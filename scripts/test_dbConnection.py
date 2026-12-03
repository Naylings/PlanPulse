
import os

import mariadb
from dotenv import load_dotenv

load_dotenv()

connection = None

try:
    connection = mariadb.connect(
        host=os.getenv("PLANPULSE_DB_HOST"),
        port=int(os.getenv("PLANPULSE_DB_PORT", "3306")),
        user=os.getenv("PLANPULSE_DB_USER"),
        password=os.getenv("PLANPULSE_DB_PASSWORD"),
        database=os.getenv("PLANPULSE_DB_NAME"),
    )

    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE(), VERSION(), CURRENT_USER()")
    result = cursor.fetchone()

    print("Koneksi database berhasil!")
    print(f"Database       : {result[0]}")
    print(f"Versi server   : {result[1]}")
    print(f"Akun terkoneksi: {result[2]}")

except mariadb.Error as error:
    print(f"Koneksi database gagal: {error}")

finally:
    if connection is not None:
        connection.close()
