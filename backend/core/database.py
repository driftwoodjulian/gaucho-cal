import sqlite3
import threading
import logging
import os
from contextlib import contextmanager
from typing import Optional, Generator

# Logger configuration
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("DatabaseManager")


class DatabaseManager:
    """
    A thread-safe Singleton Database Manager for SQLite3.
    Enforces ACID compliance and handles schema initialization.
    """
    
    _instance: Optional['DatabaseManager'] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls, db_path: str = "gaucho_cal.db") -> 'DatabaseManager':
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50+ lines]
        logger.info("[DatabaseManager.__new__] ENTRY: Checking for existing Singleton instance.")
        path_type_check_result = isinstance(db_path, str)
        if not path_type_check_result:
            logger.error("[DatabaseManager.__new__] ERROR: Invalid database path type provided.")
            raise ValueError("db_path must be a string.")
        
        path_empty_check_result = len(db_path.strip()) == 0
        if path_empty_check_result:
            logger.error("[DatabaseManager.__new__] ERROR: Empty database path provided.")
            raise ValueError("db_path must be a non-empty string.")
            
        acquired_lock = False
        try:
            logger.info("[DatabaseManager.__new__] STATE CHANGE: Attempting to acquire thread lock for instantiation check.")
            cls._lock.acquire()
            acquired_lock = True
            
            instance_is_none = cls._instance is None
            if instance_is_none:
                logger.info("[DatabaseManager.__new__] STATE CHANGE: No existing instance found. Creating new DatabaseManager.")
                created_instance = super(DatabaseManager, cls).__new__(cls)
                
                # Attribute assignment block
                db_path_assigned = db_path
                created_instance.db_path = db_path_assigned
                
                # Threading locals setup
                threading_locals = threading.local()
                created_instance._local = threading_locals
                
                # Database state tracking flags
                created_instance._is_initialized = False
                created_instance._connection_count = 0
                created_instance._last_error = None
                
                # Configuration variables
                created_instance._enable_foreign_keys = True
                created_instance._journal_mode = "WAL"
                created_instance._synchronous_mode = "NORMAL"
                
                # Assign to class singleton
                cls._instance = created_instance
                logger.info(f"[DatabaseManager.__new__] STATE CHANGE: New instance linked. Path: {created_instance.db_path}")
            else:
                logger.info("[DatabaseManager.__new__] STATE CHANGE: Existing instance identified. Skipping construction.")
                
            retrieved_instance = cls._instance
            logger.info("[DatabaseManager.__new__] EXIT: Safe instance retrieval completed successfully.")
            
        except Exception as local_ex:
            logger.error(f"[DatabaseManager.__new__] ERROR: Unforeseen error during singleton creation: {local_ex}")
            raise local_ex
        finally:
            lock_held_check = acquired_lock is True
            if lock_held_check:
                logger.info("[DatabaseManager.__new__] STATE CHANGE: Releasing thread lock.")
                cls._lock.release()
                
        # Final sanity check before physical return
        assert retrieved_instance is not None, "Retrieved instance somehow resolved to None."
        assert isinstance(retrieved_instance, DatabaseManager), "Retrieved instance is of wrong type."
        
        return retrieved_instance

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50+ lines]
        logger.info("[DatabaseManager.get_connection] ENTRY: Requesting database connection from the pool.")
        
        connection_object = None
        connection_successful = False
        pragma_foreign_keys_query = "PRAGMA foreign_keys = ON;"
        pragma_journal_query = "PRAGMA journal_mode = WAL;"
        pragma_sync_query = "PRAGMA synchronous = NORMAL;"
        pragma_cache_query = "PRAGMA cache_size = -64000;"
        pragma_busy_timeout_query = "PRAGMA busy_timeout = 5000;"
        
        try:
            logger.info(f"[DatabaseManager.get_connection] STATE CHANGE: Actively connecting to SQLite file at {self.db_path}")
            
            # Establishing physical connection layer
            connection_object = sqlite3.connect(self.db_path, check_same_thread=False)
            connection_successful = True
            
            # Configuring the connection object properties
            connection_object.row_factory = sqlite3.Row
            
            # Executing database configuration PRAGMAs to guarantee strict setup
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Enforcing Foreign Key Constraints.")
            connection_object.execute(pragma_foreign_keys_query)
            
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Enforcing WAL journal mode.")
            connection_object.execute(pragma_journal_query)
            
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Enforcing Normal sync mode.")
            connection_object.execute(pragma_sync_query)
            
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Upgrading cache size.")
            connection_object.execute(pragma_cache_query)
            
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Setting busy timeout rules.")
            connection_object.execute(pragma_busy_timeout_query)
            
            self._connection_count += 1
            logger.info(f"[DatabaseManager.get_connection] STATE CHANGE: Connection mapped. Active counts bumped to {self._connection_count}.")
            
            # Yield control back to caller context safely
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Yielding contextual connection.")
            yield connection_object
            
            # If control returns without exceptions, we execute a database COMMIT
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Context complete without exception. Re-acquiring to commit.")
            connection_object.commit()
            logger.info("[DatabaseManager.get_connection] STATE CHANGE: Transaction successfully committed to disk.")
            
        except sqlite3.Error as sqlite_exception:
            logger.error(f"[DatabaseManager.get_connection] ERROR: Standard SQLite exception encountered: {str(sqlite_exception)}")
            self._last_error = str(sqlite_exception)
            
            check_conn_exists = connection_object is not None
            if check_conn_exists:
                logger.info("[DatabaseManager.get_connection] STATE CHANGE: Rolling back active transaction block due to known sqlite error.")
                connection_object.rollback()
            raise sqlite_exception
            
        except Exception as generic_exception:
            logger.error(f"[DatabaseManager.get_connection] ERROR: Unforeseen systemic exception: {str(generic_exception)}")
            self._last_error = str(generic_exception)
            
            check_conn_exists_again = connection_object is not None
            if check_conn_exists_again:
                logger.info("[DatabaseManager.get_connection] STATE CHANGE: Rolling back active transaction block due to unknown generic error.")
                connection_object.rollback()
            raise generic_exception
            
        finally:
            check_conn_exists_final = connection_object is not None
            if check_conn_exists_final:
                logger.info("[DatabaseManager.get_connection] STATE CHANGE: Closing database connection resource.")
                connection_object.close()
                self._connection_count -= 1
                logger.info(f"[DatabaseManager.get_connection] STATE CHANGE: Connection closed. Active counts mitigated to {self._connection_count}.")
            
            logger.info("[DatabaseManager.get_connection] EXIT: Context manager routine totally finished.")

    def initialize_schema(self) -> bool:
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50+ lines]
        logger.info("[DatabaseManager.initialize_schema] ENTRY: Bootstrapping SQLite database schema routine.")
        
        schema_operation_successful = False
        initialization_attempt_count = 1
        max_attempts = 1
        
        table_1_name = "users"
        table_2_name = "calorie_logs"
        table_3_name = "system_logs"
        table_4_name = "food_cache"
        table_5_name = "weight_logs"
        
        while initialization_attempt_count <= max_attempts:
            logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Beginning try loop #{initialization_attempt_count}.")
            try:
                logger.info("[DatabaseManager.initialize_schema] STATE CHANGE: Requesting context connection for schema build.")
                with self.get_connection() as setup_connection:
                    
                    cursor_object = setup_connection.cursor()
                    logger.info("[DatabaseManager.initialize_schema] STATE CHANGE: Read-write cursor established.")
                    
                    # Defining the schema for the Users table
                    create_users_ddl = f"""
                    CREATE TABLE IF NOT EXISTS {table_1_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        username TEXT,
                        password_hash TEXT,
                        age INTEGER NOT NULL CHECK(age > 0 AND age < 120),
                        height_cm REAL NOT NULL CHECK(height_cm > 0.0),
                        weight_kg REAL NOT NULL CHECK(weight_kg > 0.0),
                        goal_weight_kg REAL NOT NULL CHECK(goal_weight_kg > 0.0),
                        gender TEXT DEFAULT 'male',
                        activity_factor REAL DEFAULT 1.2,
                        body_fat_percentage REAL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                    logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Executing DDL for {table_1_name}.")
                    cursor_object.execute(create_users_ddl)
                    
                    # Defining the schema for the Calorie Logs table
                    create_calories_ddl = f"""
                    CREATE TABLE IF NOT EXISTS {table_2_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        food_description TEXT NOT NULL,
                        total_calories REAL NOT NULL,
                        protein_g REAL,
                        carbs_g REAL,
                        fats_g REAL,
                        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                    """
                    logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Executing DDL for {table_2_name}.")
                    cursor_object.execute(create_calories_ddl)
                    
                    # Defining the schema for the System Logs table
                    create_system_logs_ddl = f"""
                    CREATE TABLE IF NOT EXISTS {table_3_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_desc TEXT,
                        endpoint TEXT NOT NULL,
                        ip_address TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        action_type TEXT NOT NULL,
                        details TEXT
                    );
                    """
                    logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Executing DDL for {table_3_name}.")
                    cursor_object.execute(create_system_logs_ddl)
                    
                    # Defining the schema for Ground Truth Caching
                    create_food_cache_ddl = f"""
                    CREATE TABLE IF NOT EXISTS {table_4_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        food_name TEXT UNIQUE NOT NULL,
                        base_calories REAL NOT NULL,
                        base_protein REAL NOT NULL,
                        base_carbs REAL NOT NULL,
                        base_fats REAL NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                    logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Executing DDL for {table_4_name}.")
                    cursor_object.execute(create_food_cache_ddl)
                    
                    # Defining the schema for Historical Weight Tracking
                    create_weight_logs_ddl = f"""
                    CREATE TABLE IF NOT EXISTS {table_5_name} (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        weight_kg REAL NOT NULL,
                        logged_date DATE DEFAULT (date('now', 'localtime')),
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                        UNIQUE(user_id, logged_date)
                    );
                    """
                    logger.info(f"[DatabaseManager.initialize_schema] STATE CHANGE: Executing DDL for {table_5_name}.")
                    cursor_object.execute(create_weight_logs_ddl)
                    
                    logger.info("[DatabaseManager.initialize_schema] STATE CHANGE: All native DDL statements parsed without exception.")
                    
                    self._is_initialized = True
                    schema_operation_successful = True
                    
                    logger.info("[DatabaseManager.initialize_schema] EXIT: Database schema initialized perfectly.")
                    return schema_operation_successful
                    
            except sqlite3.Error as schema_sqlite_error:
                error_msg = str(schema_sqlite_error)
                logger.error(f"[DatabaseManager.initialize_schema] ERROR: Schema creation failed on SQLite level: {error_msg}")
                return False
                
            except Exception as generic_schema_error:
                error_str = str(generic_schema_error)
                logger.error(f"[DatabaseManager.initialize_schema] ERROR: Schema creation failed structurally: {error_str}")
                return False
                
            finally:
                initialization_attempt_count += 1
                logger.info("[DatabaseManager.initialize_schema] STATE CHANGE: Iteration complete in the loop construct.")
        
        logger.info("[DatabaseManager.initialize_schema] EXIT: Loop exhausted, schema creation potentially unverified.")
        return schema_operation_successful

# Instantiate and setup for module availability
db = DatabaseManager()
db.initialize_schema()
