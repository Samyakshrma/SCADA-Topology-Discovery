import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import os
class Database:

    def __init__(self):
        self._connection =None
        self.dbname = os.getenv("dbname")
        self.dbuser = os.getenv("dbuser")
        self.dbpassword = os.getenv("dbpassword")
        self.dbhost = os.getenv("dbhost")
        self.dbport = os.getenv("dbport")
    # _connection = None

    def get_connection(self):
        if self._connection is None:
            self._connection = psycopg2.connect(
                dbname=self.dbname,
                user=self.dbuser,
                password=self.dbpassword,
                host=self.dbhost,
                port=self.dbport
            )
        print("Connected")
        return self._connection

    def get_cursor(self):
        conn = Database.get_connection()
        return conn.cursor(cursor_factory=RealDictCursor)

    def close_connection(self):
        if self._connection is not None:
            self._connection.close()
            self._connection = None
