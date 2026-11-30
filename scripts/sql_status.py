"""Read-only diagnostic for this project's dedicated SQL Server database."""
import pyodbc

connection = pyodbc.connect("DRIVER={ODBC Driver 17 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=NZEnergyChurnPortfolioP3;Trusted_Connection=yes;TrustServerCertificate=yes;", timeout=10)
connection.timeout = 10
for row in connection.execute("SELECT session_id,status,command,wait_type,wait_time,blocking_session_id FROM sys.dm_exec_requests WHERE database_id=DB_ID() AND session_id<>@@SPID"):
    print(tuple(row), flush=True)
for row in connection.execute("SELECT SUBSTRING(t.text,1,500) FROM sys.dm_exec_requests r CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) t WHERE r.database_id=DB_ID() AND r.session_id<>@@SPID"):
    print(tuple(row), flush=True)
connection.close()
