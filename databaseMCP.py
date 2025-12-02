from typing import Any, Dict
import os 
import logging
import mysql.connector
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("mysql-DB-Server")




# Database connection configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "passwd": os.getenv("DB_PASSWORD", "password"), 
    "db": os.getenv("DB_NAME", "testing"),  
    "port": int(os.getenv("DB_PORT", 3306))
}


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("mysql-DB-Server")



# Connect to MySQL database
def get_connection():
    try:
        logger.info("Establishing database connection...")
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as e:
        logger.error(f"Database connection error: {e}")
        raise





@mcp.resource("mysql://schema")
def get_schema() -> Dict[str, Any]:
    """Provide database table structure information 
    List all schemas in the database"""
    conn = get_connection()
    cursor = None
    try:
        # Create dictionary cursor
        cursor = conn.cursor(dictionary=True)
        # Get all table names
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        table_names = [list(table.values())[0] for table in tables]
        logger.info(f"Found tables: {table_names}")
        # Get structure for each table
        schema = {}
        for table_name in table_names:
            cursor.execute(f"DESCRIBE `{table_name}`")
            columns = cursor.fetchall()
            table_schema = []
            for column in columns:
                table_schema.append({
                    "name": column["Field"],
                    "type": column["Type"],
                    "null": column["Null"],
                    "key": column["Key"],
                    "default": column["Default"],
                    "extra": column["Extra"]
                })
            schema[table_name] = table_schema
        return {
            "database": DB_CONFIG["db"],
            "tables": schema
        }
    finally:
        if cursor:
            cursor.close()
        conn.close()



@mcp.tool()
def query_data(sql: str) -> Dict[str, Any]:
    """Execute any SQL query and return results."""
    # if not is_safe_query(sql):
    #     return {
    #         "success": False,
    #         "error": "Potentially unsafe query detected. Only SELECT queries are allowed."
    #     }
    logger.info(f"Executing query: {sql}")
    conn = get_connection()
    cursor = None
    try:
        # Create dictionary cursor
        cursor = conn.cursor(dictionary=True)
        # Start read and Write transaction
        cursor.execute("SET TRANSACTION READ WRITE")
        cursor.execute("START TRANSACTION")
        try:
            cursor.execute(sql)
            results = cursor.fetchall()
            conn.commit()
            # Convert results to serializable format
            logger.info(results)
            return {
                "success": True,
                "results": results,
                "rowCount": len(results)
            }
        except Exception as e:
            conn.rollback()
            return {
                "success": False,
                "error": str(e)
            }
    finally:
        if cursor:
            cursor.close()
        conn.close()



@mcp.tool("Get_database_version_info")
def query_data(sql: str) -> Dict[str, Any]:
    """execute eql query and return the database version information."""
    conn = get_connection()
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        results = cursor.fetchone()[0]

        return {
                "success": True,
                "results": results,
                "rowCount": len(results)
            }
    finally:
        if cursor:
            cursor.close()
        conn.close()


def validate_config():
    """Validate database configuration"""
    required_vars = ["DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME"]
    logger.info("Validating database configuration...")
    logger.info(f"Current DB Config: {"".join([var for var in required_vars if not os.getenv(var)])}")
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        logger.warning(f"Missing environment variables: {', '.join(missing)}")
        logger.warning("Using default values, which may not work in production.")




if __name__ == "__main__":
    validate_config()
    mcp.run()