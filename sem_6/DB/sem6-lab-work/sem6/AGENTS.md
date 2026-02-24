# AGENTS.md - Oracle SQL Database Project

## Project Overview

This is an Oracle SQL academic project implementing a database schema with audit logging and point-in-time recovery capabilities for managing students and groups.

## Build/Test/Execution Commands

### Database Setup
```bash
# Start Oracle database container
docker-compose up -d

# Execute SQL scripts in order (requires SQL*Plus or SQL Developer):
sqlplus SYSTEM/oracle@localhost:1521/ORCL @01_create_user.sql
sqlplus LR2/student_password@localhost:1521/ORCL @02_create_schema.sql
sqlplus LR2/student_password@localhost:1521/ORCL @03_insert_groups.sql
sqlplus LR2/student_password@localhost:1521/ORCL @04_insert_students_with_logging.sql
sqlplus LR2/student_password@localhost:1521/ORCL @05_test_rollback.sql
sqlplus LR2/student_password@localhost:1521/ORCL @06_cleanup_schema.sql
```

### Testing Individual Procedures
```sql
-- Test full database recovery
BEGIN
    LR2.restore_database_to_timestamp(TIMESTAMP '2026-02-15 15:00:07');
END;
/

-- Restore student-group relationships after group restoration
BEGIN
    LR2.restore_students_groups_after_restore(TIMESTAMP '2026-02-15 15:00:07');
END;
/

-- Verify results
SELECT * FROM LR2.STUDENTS;
SELECT * FROM LR2.GROUPS;
SELECT * FROM LR2.STUDENTS_LOG ORDER BY ACTION_TIMESTAMP;
SELECT * FROM LR2.GROUPS_LOG ORDER BY ACTION_TIMESTAMP;
```

## Code Style Guidelines

### SQL File Organization
- **Naming**: Sequential numbering (01-06) + descriptive name: `02_create_schema.sql`
- **Execution order**: Files must run in numeric order
- **Comments**: Use Russian for business logic, SQL for technical terms

### Naming Conventions

| Element | Pattern | Example |
|---------|---------|---------|
| Tables | UPPERCASE, plural | `STUDENTS`, `GROUPS`, `STUDENTS_LOG` |
| Columns | UPPERCASE, descriptive | `ACTION_TIMESTAMP`, `GROUP_ID` |
| Triggers | `trg_` + table + action | `trg_students_logging` |
| Procedures | `restore_` + object + method | `restore_students_to_timestamp` |
| Constraints | `fk_` prefix | `fk_students_groups` |
| Schema | UPPERCASE abbreviation | `LR2` |

### SQL Formatting
- **Keywords**: UPPERCASE (`CREATE`, `SELECT`, `BEGIN`)
- **Identifiers**: UPPERCASE (`STUDENTS`, `GROUP_ID`)
- **Indentation**: 4 spaces for nested blocks
- **Line breaks**: Each major clause on new line
- **Schema prefix**: Always use `LR2.` prefix for all objects

### PL/SQL Structure
```sql
CREATE OR REPLACE TRIGGER LR2.trg_example
AFTER INSERT OR UPDATE OR DELETE ON LR2.TABLE_NAME
FOR EACH ROW
BEGIN
    IF INSERTING THEN
        -- logic
    ELSIF UPDATING THEN
        -- logic
    ELSIF DELETING THEN
        -- logic
    END IF;
END;
/
```

### Error Handling
- Always use exception blocks for user/schema operations
- Check specific SQLCODE values: `ORA-01918` (user does not exist)
- Use `WHEN OTHERS THEN` with conditional re-raise

### Data Types
- **IDs**: `NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY`
- **Names**: `VARCHAR2(100) NOT NULL`
- **Timestamps**: `TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- **Foreign keys**: `NUMBER` with explicit `REFERENCES` constraint

## Project Structure

```
01_create_user.sql          # Create LR2 schema (run as SYSTEM/SYS)
02_create_schema.sql        # Tables, triggers, procedures (run as LR2)
03_insert_groups.sql        # Seed data for groups
04_insert_students_with_logging.sql  # Test operations
05_test_rollback.sql        # Point-in-time recovery tests
06_cleanup_schema.sql       # Drop all objects
docker-compose.yml          # Oracle DB container setup
```

## Key Procedures

- `restore_database_to_timestamp(p_timestamp)` - Restore entire database to specified timestamp
- `restore_students_groups_after_restore(p_timestamp)` - Restore student-group relationships after restoration

## Testing Checklist

Before committing changes:
1. Run scripts in order from 01 to 05
2. Verify audit logs contain expected entries
3. Test recovery procedures with different timestamps
4. Run cleanup script (06) and verify clean state
5. Re-run full sequence to confirm idempotency
